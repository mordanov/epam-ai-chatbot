import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class EvaluationRunOut(BaseModel):
    id: uuid.UUID
    dataset: str
    model_name: str
    prompt_version: str
    status: str
    total_cases: int
    passed_cases: int
    tool_selection_accuracy: float | None
    started_at: datetime
    completed_at: datetime | None


class EvaluationResultOut(BaseModel):
    case_key: str
    category: str
    question: str
    expected_tools: list[str]
    actual_tools: list[str]
    passed: bool
    details: dict[str, Any]


class EvaluationRunDetail(EvaluationRunOut):
    results: list[EvaluationResultOut]
