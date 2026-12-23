import pytest

from app.agent.tool_adapter import (
    build_registered_tool,
    namespaced,
    to_openai_tool,
    validate_arguments,
)
from app.agent.tool_registry import RegisteredTool

pytestmark = pytest.mark.unit

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "properties": {
        "latitude": {"type": "number", "minimum": -90, "maximum": 90},
        "mode": {"type": "string", "enum": ["a", "b"]},
    },
    "required": ["latitude"],
    "additionalProperties": False,
}


def _tool() -> RegisteredTool:
    tool = build_registered_tool("weather", "get_forecast", "desc", SCHEMA)
    assert tool is not None
    return tool


def test_names_are_namespaced() -> None:
    assert namespaced("news", "search_news") == "news__search_news"
    assert _tool().name == "weather__get_forecast"


def test_schema_constraints_survive_conversion() -> None:
    converted = to_openai_tool(_tool())
    params = converted["parameters"]
    assert converted["type"] == "function" and converted["strict"] is False
    assert params["required"] == ["latitude"]
    assert params["properties"]["mode"]["enum"] == ["a", "b"]
    assert params["properties"]["latitude"]["maximum"] == 90
    assert params["additionalProperties"] is False
    assert "$schema" not in params


def test_missing_object_shape_is_filled() -> None:
    tool = build_registered_tool("news", "top", "d", {})
    assert tool is not None
    assert tool.input_schema == {"type": "object", "properties": {}}


def test_invalid_name_or_schema_is_skipped() -> None:
    assert build_registered_tool("news", "bad name!", "d", {}) is None
    assert build_registered_tool("news", "x" * 70, "d", {}) is None
    assert build_registered_tool("news", "ok", "d", {"type": "nonsense"}) is None


@pytest.mark.parametrize(
    ("arguments", "valid"),
    [
        ({"latitude": 10}, True),
        ({}, False),  # required missing
        ({"latitude": 100}, False),  # range
        ({"latitude": 1, "mode": "c"}, False),  # enum
        ({"latitude": 1, "extra": 1}, False),  # additionalProperties
        (["not", "an", "object"], False),
        (None, False),
    ],
)
def test_validate_arguments(arguments: object, valid: bool) -> None:
    assert (validate_arguments(_tool(), arguments) is None) is valid
