import argparse
import json
from pathlib import Path

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.orchestrator import Orchestrator
from app.evaluation.dataset import CaseFile, load_dataset
from app.evaluation.recorded import (
    FixtureExecutor,
    FixtureRegistry,
    RecordedLLM,
    load_fixtures,
)
from app.evaluation.run import amain
from app.evaluation.runner import run_evaluation
from app.main import create_app
from app.models import EvaluationCase, EvaluationResult, EvaluationRun
from tests.integration.conftest import needs_db

pytestmark = [pytest.mark.integration, needs_db]
ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "evaluation/datasets/baseline-v1.json"
FIXTURES = ROOT / "evaluation/fixtures/baseline-v1-decisions.json"
DISCOVERY = ROOT / "evaluation/fixtures/tool-discovery.json"


def factory_for(fixtures_path: Path = FIXTURES):  # type: ignore[no-untyped-def]
    fixtures = load_fixtures(fixtures_path)
    registry = FixtureRegistry(DISCOVERY)
    executor = FixtureExecutor(fixtures.tool_results)

    def factory(case: CaseFile) -> Orchestrator:
        return Orchestrator(
            RecordedLLM(fixtures.decisions[case.id]),
            registry,
            executor,
            max_iterations=5,
            timeout_seconds=5,
        )

    return factory


async def test_run_is_persisted_and_served_by_api(db: async_sessionmaker[AsyncSession]) -> None:
    dataset = load_dataset(DATASET)
    report = await run_evaluation(
        db, dataset, factory_for(), model_name="recorded-fixtures", mode="deterministic"
    )
    assert len(report.outcomes) == len(dataset.cases) >= 20
    assert report.passed == len(report.outcomes) and report.accuracy == 1.0

    async with db() as session:
        run = (await session.scalars(select(EvaluationRun))).one()
        assert run.status == "completed" and run.completed_at is not None
        assert run.total_cases == run.passed_cases == len(dataset.cases)
        assert float(run.tool_selection_accuracy or 0) == 1.0
        assert await session.scalar(select(func.count()).select_from(EvaluationResult)) == len(
            dataset.cases
        )
        assert await session.scalar(select(func.count()).select_from(EvaluationCase)) == len(
            dataset.cases
        )

    app = create_app()
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        runs = (await client.get("/api/v1/evaluations")).json()
        assert runs[0]["dataset"] == "baseline v1.0" and runs[0]["tool_selection_accuracy"] == 1.0
        detail = (await client.get(f"/api/v1/evaluations/{runs[0]['id']}")).json()
        assert len(detail["results"]) == len(dataset.cases)
        combined = next(r for r in detail["results"] if r["case_key"] == "C01")
        assert combined["expected_tools"] == combined["actual_tools"] == ["news", "weather"]
        missing = await client.get("/api/v1/evaluations/00000000-0000-0000-0000-000000000000")
        assert missing.status_code == 404


async def test_wrong_tool_choices_are_counted_as_failures(
    db: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    fixtures = json.loads(FIXTURES.read_text())
    fixtures["decisions"]["G01"]["calls"] = fixtures["decisions"]["N01"]["calls"]  # needless call
    fixtures["decisions"]["W01"]["calls"] = []  # missing call
    fixtures["decisions"]["C01"]["calls"] = fixtures["decisions"]["W01"]["calls"] or [
        c for c in fixtures["decisions"]["C01"]["calls"] if c["tool"].startswith("weather")
    ]  # one category missing
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(fixtures))
    dataset = load_dataset(DATASET)
    report = await run_evaluation(
        db, dataset, factory_for(broken), model_name="recorded-fixtures", mode="deterministic"
    )
    failed = {o.case_id for o in report.outcomes if not o.passed}
    assert failed == {"G01", "W01", "C01"}
    assert report.passed == len(dataset.cases) - 3
    assert report.accuracy == pytest.approx((len(dataset.cases) - 3) / len(dataset.cases), abs=1e-4)
    async with db() as session:
        run = (await session.scalars(select(EvaluationRun))).one()
        assert run.passed_cases == len(dataset.cases) - 3
        failures = (
            await session.scalars(
                select(EvaluationResult).where(EvaluationResult.passed.is_(False))
            )
        ).all()
        assert len(failures) == 3


async def test_dataset_is_stored_once_per_version(db: async_sessionmaker[AsyncSession]) -> None:
    dataset = load_dataset(DATASET)
    for _ in range(2):
        await run_evaluation(
            db, dataset, factory_for(), model_name="recorded-fixtures", mode="deterministic"
        )
    async with db() as session:
        assert await session.scalar(select(func.count()).select_from(EvaluationCase)) == len(
            dataset.cases
        )
        assert await session.scalar(select(func.count()).select_from(EvaluationRun)) == 2


async def test_cli_runs_deterministic_evaluation_and_prints_report(
    db: async_sessionmaker[AsyncSession], capsys: pytest.CaptureFixture[str]
) -> None:
    args = argparse.Namespace(
        dataset=str(DATASET), fixtures=str(FIXTURES), discovery=str(DISCOVERY), live=False
    )
    exit_code = await amain(args)
    out = capsys.readouterr()
    assert exit_code == 0
    assert "Tool Selection Accuracy: 20/20 = 100.00% (target >= 90%): MET" in out.out
    assert "deterministic" in out.err and "does not measure a live model" in out.err
    async with db() as session:
        assert await session.scalar(select(func.count()).select_from(EvaluationRun)) == 1
