"""Deterministic stand-ins: recorded model decisions and mocked MCP execution.

These let the evaluation run with no OpenAI cost and no network. They test the metric,
the category mapping and persistence, not the live model (see evaluation/README.md).
"""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from app.agent.llm import FunctionCall, LLMResponse
from app.agent.tool_adapter import build_registered_tool
from app.agent.tool_registry import RegisteredTool, ToolOutcome


class RecordedCall(BaseModel):
    tool: str  # namespaced tool name
    arguments: dict[str, Any]


class RecordedDecision(BaseModel):
    calls: list[RecordedCall]
    final: str


class Fixtures(BaseModel):
    description: str
    decisions: dict[str, RecordedDecision]
    tool_results: dict[str, Any]  # namespaced tool name -> canned result


def load_fixtures(path: str | Path) -> Fixtures:
    return Fixtures.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


class RecordedLLM:
    """First turn returns the recorded function calls; the next turn returns the final text."""

    model_name = "recorded-fixtures"

    def __init__(self, decision: RecordedDecision) -> None:
        self._decision = decision
        self._turn = 0

    async def create(
        self,
        *,
        instructions: str,
        input_items: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        previous_response_id: str | None,
    ) -> LLMResponse:
        self._turn += 1
        if self._turn == 1 and self._decision.calls:
            calls = [
                FunctionCall(f"call_{i}", c.tool, json.dumps(c.arguments))
                for i, c in enumerate(self._decision.calls)
            ]
            return LLMResponse("resp_1", "", calls)
        return LLMResponse(f"resp_{self._turn}", self._decision.final)


class FixtureRegistry:
    def __init__(self, discovery_path: str | Path) -> None:
        raw = json.loads(Path(discovery_path).read_text(encoding="utf-8"))
        self._tools: list[RegisteredTool] = []
        for server in ("weather", "news"):
            for tool in raw[server]:
                item = build_registered_tool(
                    server, tool["name"], tool["description"], tool["inputSchema"]
                )
                if item is not None:
                    self._tools.append(item)

    def tools(self) -> list[RegisteredTool]:
        return list(self._tools)

    def unavailable_servers(self) -> list[str]:
        return []


class FixtureExecutor:
    def __init__(self, results: dict[str, Any]) -> None:
        self._results = results

    async def execute(self, tool: RegisteredTool, arguments: dict[str, Any]) -> ToolOutcome:
        if tool.name not in self._results:
            return ToolOutcome("error", None, 0, "No fixture for this tool.")
        return ToolOutcome("success", self._results[tool.name], 1)
