"""Start a deterministic evaluation run from the API.

Deterministic mode only: no OpenAI call and no provider call, so it is free and safe to
expose. One run at a time, plus a cooldown, because the endpoint is public.
"""

import asyncio
import time
import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.errors import AppError, ErrorCode
from app.evaluation.dataset import load_dataset
from app.evaluation.factory import DETERMINISTIC_MODEL, deterministic_factory
from app.evaluation.runner import run_evaluation


class EvaluationRunService:
    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession], settings: Settings) -> None:
        self._sessionmaker = sessionmaker
        self._settings = settings
        self._lock = asyncio.Lock()
        self._last_finished: float | None = None

    async def run(self) -> uuid.UUID:
        if self._lock.locked():
            raise AppError(ErrorCode.EVALUATION_BUSY)
        async with self._lock:
            cooldown = self._settings.evaluation_run_cooldown_seconds
            if (
                self._last_finished is not None
                and time.monotonic() - self._last_finished < cooldown
            ):
                raise AppError(ErrorCode.EVALUATION_BUSY)
            s = self._settings
            dataset = await asyncio.to_thread(load_dataset, s.evaluation_dataset)
            factory = await asyncio.to_thread(
                deterministic_factory,
                dataset,
                Path(s.evaluation_fixtures),
                Path(s.evaluation_discovery),
                s,
            )
            try:
                report = await run_evaluation(
                    self._sessionmaker,
                    dataset,
                    factory,
                    model_name=DETERMINISTIC_MODEL,
                    mode="deterministic",
                )
            finally:
                self._last_finished = time.monotonic()
            return uuid.UUID(report.run_id)
