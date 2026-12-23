"""Read the manual groundedness review file. The score is manual; nothing is computed by a model."""

import json
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from app.logging import get_logger
from app.schemas.evaluation import GroundednessOut, GroundednessReviewOut

log = get_logger(__name__)


class _ReviewFile(BaseModel):
    rubric_version: str
    reviewer: str
    review_date: str
    reviews: list[GroundednessReviewOut] = Field(min_length=1)


def load_groundedness(path: str) -> GroundednessOut:
    file = Path(path)
    if not file.is_file():
        return GroundednessOut(available=False)
    try:
        data = _ReviewFile.model_validate(json.loads(file.read_text(encoding="utf-8")))
    except (OSError, ValueError, ValidationError):
        log.warning("groundedness review file is not valid")
        return GroundednessOut(available=False)
    if any(r.score not in (0, 1) for r in data.reviews):  # rubric: only 0 or 1
        log.warning("groundedness review file has a score outside 0/1")
        return GroundednessOut(available=False)
    passed = sum(r.score for r in data.reviews)
    total = len(data.reviews)
    return GroundednessOut(
        available=True,
        rubric_version=data.rubric_version,
        reviewer=data.reviewer,
        review_date=data.review_date,
        reviewed=total,
        passed=passed,
        failed=total - passed,
        rate=passed / total,
        reviews=data.reviews,
    )
