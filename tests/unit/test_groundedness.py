import json
from pathlib import Path

import httpx
import pytest

from app.services.groundedness import load_groundedness

pytestmark = pytest.mark.unit


def write(path: Path, reviews: list[dict[str, object]]) -> str:
    path.write_text(
        json.dumps(
            {
                "rubric_version": "1.0",
                "reviewer": "R",
                "review_date": "2026-12-23",
                "reviews": reviews,
            }
        )
    )
    return str(path)


def test_missing_file_means_no_review_not_a_made_up_result(tmp_path: Path) -> None:
    result = load_groundedness(str(tmp_path / "none.json"))
    assert result.available is False and result.reviewed == 0 and result.rate is None


def test_counts_come_from_the_recorded_scores(tmp_path: Path) -> None:
    reviews = [{"case_id": f"W0{i}", "score": 1} for i in range(1, 9)]
    reviews += [
        {"case_id": "N01", "score": 0, "explanation": "date not in tool output"},
        {"case_id": "N02", "score": 0, "explanation": "invented source"},
    ]
    result = load_groundedness(write(tmp_path / "g.json", reviews))
    assert (result.reviewed, result.passed, result.failed) == (10, 8, 2)
    assert result.rate == 0.8 and result.reviewer == "R"
    assert [r.case_id for r in result.reviews if r.score == 0] == ["N01", "N02"]


@pytest.mark.parametrize("bad", [[{"case_id": "W01", "score": 2}], []])
def test_invalid_review_files_are_ignored(tmp_path: Path, bad: list[dict[str, object]]) -> None:
    assert load_groundedness(write(tmp_path / "g.json", bad)).available is False


def test_corrupt_json_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "g.json"
    path.write_text("{not json")
    assert load_groundedness(str(path)).available is False


async def test_groundedness_endpoint_without_a_review_file(client: httpx.AsyncClient) -> None:
    body = (await client.get("/api/v1/evaluations/groundedness")).json()
    assert body["available"] is False
