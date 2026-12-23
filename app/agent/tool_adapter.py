"""Namespacing, schema conversion and argument validation for MCP tools."""

import re
from typing import Any

from jsonschema import SchemaError, ValidationError
from jsonschema.validators import validator_for

from app.agent.tool_registry import RegisteredTool
from app.logging import get_logger

log = get_logger(__name__)
SEPARATOR = "__"
_OPENAI_NAME = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def namespaced(server: str, tool_name: str) -> str:
    return f"{server}{SEPARATOR}{tool_name}"


def build_registered_tool(
    server: str, tool_name: str, description: str, input_schema: dict[str, Any]
) -> RegisteredTool | None:
    """Return None (and log) when the tool cannot be exposed to the model safely."""
    name = namespaced(server, tool_name)
    if not _OPENAI_NAME.match(name):
        log.warning("tool skipped: name not valid for OpenAI", extra={"tool": name})
        return None
    schema = {k: v for k, v in input_schema.items() if k != "$schema"}
    schema.setdefault("type", "object")
    schema.setdefault("properties", {})
    try:
        validator_for(schema).check_schema(schema)
    except SchemaError:
        log.warning("tool skipped: invalid input schema", extra={"tool": name})
        return None
    return RegisteredTool(name, server, tool_name, description, schema)


def to_openai_tool(tool: RegisteredTool) -> dict[str, Any]:
    """Responses API function tool. Not strict, so required/enum/range constraints stay intact."""
    return {
        "type": "function",
        "name": tool.name,
        "description": tool.description[:1024],
        "parameters": tool.input_schema,
        "strict": False,
    }


def validate_arguments(tool: RegisteredTool, arguments: Any) -> str | None:
    """Return an error message for the model, or None when the arguments are valid."""
    if not isinstance(arguments, dict):
        return "Arguments must be a JSON object."
    validator = validator_for(tool.input_schema)(tool.input_schema)
    try:
        validator.validate(arguments)
    except ValidationError as exc:
        path = ".".join(str(p) for p in exc.absolute_path) or "(root)"
        return f"Invalid arguments at {path}: {exc.message[:300]}"
    return None
