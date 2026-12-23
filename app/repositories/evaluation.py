import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.evaluation.dataset import DatasetFile
from app.models import (
    EvaluationCase,
    EvaluationDataset,
    EvaluationResult,
    EvaluationRun,
)


class EvaluationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def upsert_dataset(
        self, data: DatasetFile
    ) -> tuple[EvaluationDataset, dict[str, uuid.UUID]]:
        """Insert the dataset and its cases once per (name, version); reuse them afterwards."""
        stmt = select(EvaluationDataset).where(
            EvaluationDataset.name == data.name, EvaluationDataset.version == data.version
        )
        dataset = (await self._s.scalars(stmt)).first()
        if dataset is None:
            dataset = EvaluationDataset(name=data.name, version=data.version)
            self._s.add(dataset)
            await self._s.flush()
            for case in data.cases:
                self._s.add(
                    EvaluationCase(
                        dataset_id=dataset.id,
                        case_key=case.id,
                        category=case.category,
                        question=case.question,
                        expected_tool_categories=case.expected_tool_categories,
                        notes=case.notes,
                    )
                )
            await self._s.flush()
        rows = await self._s.scalars(
            select(EvaluationCase).where(EvaluationCase.dataset_id == dataset.id)
        )
        return dataset, {c.case_key: c.id for c in rows}

    async def create_run(
        self, dataset_id: uuid.UUID, model_name: str, prompt_version: str, total: int
    ) -> EvaluationRun:
        run = EvaluationRun(
            dataset_id=dataset_id,
            model_name=model_name[:100],
            prompt_version=prompt_version,
            status="running",
            total_cases=total,
            passed_cases=0,
        )
        self._s.add(run)
        await self._s.flush()
        return run

    async def add_result(
        self,
        run_id: uuid.UUID,
        case_id: uuid.UUID,
        expected: list[str],
        actual: list[str],
        passed: bool,
        details: dict[str, Any],
    ) -> None:
        self._s.add(
            EvaluationResult(
                run_id=run_id,
                case_id=case_id,
                expected_tools=expected,
                actual_tools=actual,
                passed=passed,
                details=details,
            )
        )
        await self._s.flush()

    async def complete_run(
        self, run: EvaluationRun, passed: int, accuracy: Decimal | None, status: str
    ) -> None:
        run.passed_cases = passed
        run.tool_selection_accuracy = accuracy
        run.status = status
        run.completed_at = datetime.now(UTC)
        await self._s.flush()

    async def list_runs(self, limit: int = 50) -> list[EvaluationRun]:
        stmt = (
            select(EvaluationRun)
            .options(selectinload(EvaluationRun.dataset))
            .order_by(EvaluationRun.started_at.desc())
            .limit(limit)
        )
        return list((await self._s.scalars(stmt)).all())

    async def get_run(self, run_id: uuid.UUID) -> EvaluationRun | None:
        stmt = (
            select(EvaluationRun)
            .where(EvaluationRun.id == run_id)
            .options(
                selectinload(EvaluationRun.dataset),
                selectinload(EvaluationRun.results).selectinload(EvaluationResult.case),
            )
        )
        return (await self._s.scalars(stmt)).first()
