import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import AppError, ErrorCode
from app.evaluation.factory import DETERMINISTIC_MODEL
from app.models import EvaluationRun
from app.repositories.evaluation import EvaluationRepository
from app.schemas.evaluation import EvaluationResultOut, EvaluationRunDetail, EvaluationRunOut


def _run_out(run: EvaluationRun) -> EvaluationRunOut:
    accuracy = run.tool_selection_accuracy
    return EvaluationRunOut(
        id=run.id,
        dataset=f"{run.dataset.name} v{run.dataset.version}",
        model_name=run.model_name,
        prompt_version=run.prompt_version,
        status=run.status,
        mode="deterministic" if run.model_name == DETERMINISTIC_MODEL else "live",
        total_cases=run.total_cases,
        passed_cases=run.passed_cases,
        tool_selection_accuracy=float(accuracy) if accuracy is not None else None,
        started_at=run.started_at,
        completed_at=run.completed_at,
    )


class EvaluationQueryService:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = EvaluationRepository(session)

    async def list(self) -> list[EvaluationRunOut]:
        return [_run_out(r) for r in await self._repo.list_runs()]

    async def get(self, run_id: uuid.UUID) -> EvaluationRunDetail:
        run = await self._repo.get_run(run_id)
        if run is None:
            raise AppError(ErrorCode.NOT_FOUND)
        results = sorted(run.results, key=lambda r: r.case.case_key)
        return EvaluationRunDetail(
            **_run_out(run).model_dump(),
            results=[
                EvaluationResultOut(
                    case_key=r.case.case_key,
                    category=r.case.category,
                    question=r.case.question,
                    expected_tools=r.expected_tools,
                    actual_tools=r.actual_tools,
                    passed=r.passed,
                    details=r.details,
                )
                for r in results
            ],
        )
