"""Deterministic evaluation wiring: recorded model decisions and mocked tool execution."""

from pathlib import Path

from app.agent.orchestrator import Orchestrator
from app.config import Settings
from app.evaluation.dataset import CaseFile, DatasetFile
from app.evaluation.recorded import (
    FixtureExecutor,
    FixtureRegistry,
    RecordedLLM,
    load_fixtures,
)
from app.evaluation.runner import OrchestratorFactory

DETERMINISTIC_MODEL = "recorded-fixtures"


def deterministic_factory(
    dataset: DatasetFile, fixtures_path: Path, discovery_path: Path, s: Settings
) -> OrchestratorFactory:
    fixtures = load_fixtures(fixtures_path)
    missing = [c.id for c in dataset.cases if c.id not in fixtures.decisions]
    if missing:
        raise SystemExit(f"No recorded decision for cases: {', '.join(missing)}")
    registry = FixtureRegistry(discovery_path)
    executor = FixtureExecutor(fixtures.tool_results)

    def factory(case: CaseFile) -> Orchestrator:
        return Orchestrator(
            RecordedLLM(fixtures.decisions[case.id]),
            registry,
            executor,
            max_iterations=s.agent_max_iterations,
            timeout_seconds=s.agent_timeout_seconds,
        )

    return factory
