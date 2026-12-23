import json
from pathlib import Path

import pytest

from app.agent.tool_adapter import validate_arguments
from app.evaluation.dataset import load_dataset
from app.evaluation.metrics import accuracy, actual_categories, case_passed
from app.evaluation.recorded import FixtureRegistry, load_fixtures

pytestmark = pytest.mark.unit
ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "evaluation/datasets/baseline-v1.json"
FIXTURES = ROOT / "evaluation/fixtures/baseline-v1-decisions.json"
DISCOVERY = ROOT / "evaluation/fixtures/tool-discovery.json"


def test_exact_set_match_semantics() -> None:
    assert case_passed([], [])
    assert case_passed(["weather", "news"], ["news", "weather"])
    assert not case_passed(["weather"], [])  # missing call
    assert not case_passed([], ["news"])  # unnecessary call
    assert not case_passed(["weather"], ["weather", "news"])  # extra category


def test_categories_collapse_duplicates_and_ignore_unknown() -> None:
    assert actual_categories(["news", "news", "weather", "shell"]) == ["news", "weather"]
    assert actual_categories([]) == []


def test_accuracy() -> None:
    assert float(accuracy(18, 20) or 0) == 0.9
    assert accuracy(0, 0) is None


def test_dataset_meets_srs() -> None:
    data = load_dataset(DATASET)
    assert len(data.cases) >= 20
    by_category = {
        c: sum(1 for x in data.cases if x.category == c)
        for c in ("weather", "news", "combined", "general")
    }
    assert all(n >= 5 for n in by_category.values()), by_category
    assert len({c.id for c in data.cases}) == len(data.cases)
    expected = {c.category: set(c.expected_tool_categories) for c in data.cases}
    assert expected["general"] == set()
    assert expected["combined"] == {"weather", "news"}


def test_fixtures_cover_every_case_and_validate_against_discovered_schemas() -> None:
    data, fixtures = load_dataset(DATASET), load_fixtures(FIXTURES)
    tools = {t.name: t for t in FixtureRegistry(DISCOVERY).tools()}
    assert {c.id for c in data.cases} == set(fixtures.decisions)
    for decision in fixtures.decisions.values():
        for c in decision.calls:
            assert c.tool in tools, c.tool
            assert validate_arguments(tools[c.tool], c.arguments) is None, c
            assert c.tool in fixtures.tool_results


def test_discovery_snapshot_is_real_mcp_output() -> None:
    raw = json.loads(DISCOVERY.read_text())
    assert {t["name"] for t in raw["news"]} == {"search_news", "get_top_headlines"}
    assert "openmeteo_get_forecast" in {t["name"] for t in raw["weather"]}
