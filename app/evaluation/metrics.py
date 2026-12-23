"""Tool Selection Accuracy: exact set match of tool categories (SRS section 9)."""

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal

from app.evaluation.dataset import CATEGORIES


def actual_categories(servers: Iterable[str]) -> list[str]:
    """Normalize executed tool servers to the sorted category set. Duplicates collapse."""
    return sorted({s for s in servers if s in CATEGORIES})


def case_passed(expected: Iterable[str], actual: Iterable[str]) -> bool:
    return set(expected) == set(actual)


def accuracy(passed: int, total: int) -> Decimal | None:
    if total == 0:
        return None
    return (Decimal(passed) / Decimal(total)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
