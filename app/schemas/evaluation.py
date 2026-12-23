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
    mode: str  # "deterministic" (recorded fixtures) or "live"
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


class GroundednessReviewOut(BaseModel):
    case_id: str
    score: int
    explanation: str | None = None


class GroundednessOut(BaseModel):
    """Manual review summary (rubric v1). `available` is false until a review file exists."""

    available: bool
    rubric_version: str | None = None
    reviewer: str | None = None
    review_date: str | None = None
    reviewed: int = 0
    passed: int = 0
    failed: int = 0
    rate: float | None = None
    reviews: list[GroundednessReviewOut] = []
