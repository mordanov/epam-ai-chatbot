"""Test doubles for the agent."""

import asyncio
import json
from typing import Any

from app.agent.llm import FunctionCall, LLMResponse
from app.agent.tool_adapter import build_registered_tool
from app.agent.tool_registry import RegisteredTool, ToolOutcome

FORECAST_SCHEMA = {
    "type": "object",
    "properties": {"latitude": {"type": "number"}, "longitude": {"type": "number"}},
    "required": ["latitude", "longitude"],
}
SEARCH_SCHEMA = {
    "type": "object",
    "properties": {"query": {"type": "string"}},
    "required": ["query"],
}


def make_tools() -> list[RegisteredTool]:
    tools = [
        build_registered_tool("weather", "get_forecast", "forecast", FORECAST_SCHEMA),
        build_registered_tool("news", "search_news", "news", SEARCH_SCHEMA),
    ]
    return [t for t in tools if t is not None]


class FakeRegistry:
    def __init__(self, tools: list[RegisteredTool], unavailable: list[str] | None = None) -> None:
        self._tools = tools
        self._unavailable = unavailable or []

    def tools(self) -> list[RegisteredTool]:
        return self._tools

    def unavailable_servers(self) -> list[str]:
        return self._unavailable


class ScriptedLLM:
    """Returns the given responses in order and records every request."""

    model_name = "scripted"

    def __init__(self, *responses: LLMResponse) -> None:
        self._responses = list(responses)
        self.requests: list[dict[str, Any]] = []

    async def create(
        self,
        *,
        instructions: str,
        input_items: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        previous_response_id: str | None,
    ) -> LLMResponse:
        self.requests.append(
            {
                "instructions": instructions,
                "input": input_items,
                "tools": tools,
                "previous": previous_response_id,
            }
        )
        return self._responses.pop(0)


def call(call_id: str, name: str, arguments: dict[str, Any] | str) -> FunctionCall:
    raw = arguments if isinstance(arguments, str) else json.dumps(arguments)
    return FunctionCall(call_id, name, raw)


class FakeExecutor:
    def __init__(self, outcomes: dict[str, ToolOutcome] | None = None, delay: float = 0) -> None:
        self.outcomes = outcomes or {}
        self.delay = delay
        self.executed: list[tuple[str, dict[str, Any]]] = []
        self.running = 0
        self.max_running = 0

    async def execute(self, tool: RegisteredTool, arguments: dict[str, Any]) -> ToolOutcome:
        self.executed.append((tool.name, arguments))
        self.running += 1
        self.max_running = max(self.max_running, self.running)
        try:
            await asyncio.sleep(self.delay)
        finally:
            self.running -= 1
        return self.outcomes.get(tool.name, ToolOutcome("success", {"ok": True}, 5))
