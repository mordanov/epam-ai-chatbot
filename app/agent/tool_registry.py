"""Interfaces between the orchestrator and whatever provides tools."""

from dataclasses import dataclass
from typing import Any, Literal, Protocol

ToolStatus = Literal["success", "error", "timeout"]


@dataclass(frozen=True)
class RegisteredTool:
    name: str  # namespaced: <server>__<tool_name>
    server: str
    tool_name: str
    description: str
    input_schema: dict[str, Any]


@dataclass(frozen=True)
class ToolOutcome:
    status: ToolStatus
    result: Any
    duration_ms: int
    error: str | None = None


class ToolRegistry(Protocol):
    def tools(self) -> list[RegisteredTool]: ...

    def unavailable_servers(self) -> list[str]: ...


class ToolExecutor(Protocol):
    async def execute(self, tool: RegisteredTool, arguments: dict[str, Any]) -> ToolOutcome: ...
