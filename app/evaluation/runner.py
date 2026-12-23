"""Run a dataset through an orchestrator and persist the run and per-case results."""

from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.orchestrator import Orchestrator
from app.agent.prompts import PROMPT_VERSION
from app.errors import AppError
from app.evaluation.dataset import CaseFile, DatasetFile
from app.evaluation.metrics import accuracy, actual_categories, case_passed
from app.logging import get_logger
from app.repositories.evaluation import EvaluationRepository

log = get_logger(__name__)
OrchestratorFactory = Callable[[CaseFile], Orchestrator]


@dataclass(frozen=True)
class CaseOutcome:
    case_id: str
    category: str
    question: str
    expected: list[str]
    actual: list[str]
    passed: bool
    error: str | None = None


@dataclass(frozen=True)
class RunReport:
    run_id: str
    dataset: str
    mode: str
    model_name: str
    outcomes: list[CaseOutcome]
    accuracy: float | None

    @property
    def passed(self) -> int:
        return sum(o.passed for o in self.outcomes)


async def run_evaluation(
    sessionmaker: async_sessionmaker[AsyncSession],
    dataset: DatasetFile,
    factory: OrchestratorFactory,
    *,
    model_name: str,
    mode: str,
) -> RunReport:
    async with sessionmaker() as session, session.begin():
        repo = EvaluationRepository(session)
        stored, case_ids = await repo.upsert_dataset(dataset)
        run = await repo.create_run(stored.id, model_name, PROMPT_VERSION, len(dataset.cases))
        run_id = run.id

    outcomes: list[CaseOutcome] = []
    for case in dataset.cases:
        expected = sorted(case.expected_tool_categories)
        error: str | None = None
        actual: list[str] = []
        called: list[str] = []
        try:
            result = await factory(case).run([], case.question)
            actual = actual_categories(c.server for c in result.tool_calls)
            called = [f"{c.server}.{c.tool}:{c.status}" for c in result.tool_calls]
        except AppError as exc:
            error = exc.code.value
            log.warning("evaluation case failed", extra={"case": case.id, "error": error})
        passed = error is None and case_passed(expected, actual)
        outcomes.append(
            CaseOutcome(case.id, case.category, case.question, expected, actual, passed, error)
        )
        async with sessionmaker() as session, session.begin():
            await EvaluationRepository(session).add_result(
                run_id,
                case_ids[case.id],
                expected,
                actual,
                passed,
                {"mode": mode, "tool_calls": called, "error": error},
            )

    passed_count = sum(o.passed for o in outcomes)
    score = accuracy(passed_count, len(outcomes))
    async with sessionmaker() as session, session.begin():
        repo = EvaluationRepository(session)
        stored_run = await session.get(type(run), run_id)
        assert stored_run is not None  # noqa: S101
        await repo.complete_run(stored_run, passed_count, score, "completed")
    return RunReport(
        str(run_id),
        f"{dataset.name} v{dataset.version}",
        mode,
        model_name,
        outcomes,
        float(score) if score is not None else None,
    )
