"""Single-agent loop on the OpenAI Responses API with function calling (ADR-001)."""

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any

from app.agent.llm import FunctionCall, LLMClient
from app.agent.prompts import build_instructions
from app.agent.sources import extract_sources, merge_sources
from app.agent.tool_adapter import to_openai_tool, validate_arguments
from app.agent.tool_registry import RegisteredTool, ToolExecutor, ToolOutcome, ToolRegistry
from app.errors import AppError, ErrorCode
from app.logging import get_logger

log = get_logger(__name__)


@dataclass(frozen=True)
class ChatTurn:
    role: str  # "user" or "assistant"
    content: str


@dataclass(frozen=True)
class ToolCallRecord:
    server: str
    tool: str
    arguments: dict[str, Any]
    status: str
    result: Any
    duration_ms: int


@dataclass
class AgentResult:
    content: str
    sources: list[dict[str, str]] = field(default_factory=list)
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    iterations: int = 0


class Orchestrator:
    def __init__(
        self,
        llm: LLMClient,
        registry: ToolRegistry,
        executor: ToolExecutor,
        *,
        max_iterations: int,
        timeout_seconds: float,
    ) -> None:
        self._llm = llm
        self._registry = registry
        self._executor = executor
        self._max_iterations = max_iterations
        self._timeout = timeout_seconds

    async def run(
        self, history: list[ChatTurn], user_message: str, language: str | None = None
    ) -> AgentResult:
        try:
            async with asyncio.timeout(self._timeout):
                return await self._loop(history, user_message, language)
        except TimeoutError as exc:
            raise AppError(ErrorCode.REQUEST_TIMEOUT) from exc

    async def _loop(
        self, history: list[ChatTurn], user_message: str, language: str | None
    ) -> AgentResult:
        tools = {t.name: t for t in self._registry.tools()}
        openai_tools = [to_openai_tool(t) for t in tools.values()]
        instructions = build_instructions(self._registry.unavailable_servers(), language=language)
        next_input: list[dict[str, Any]] = [
            {"role": turn.role, "content": turn.content} for turn in history
        ]
        next_input.append({"role": "user", "content": user_message})

        result = AgentResult(content="")
        previous_id: str | None = None
        for iteration in range(1, self._max_iterations + 1):
            result.iterations = iteration
            response = await self._llm.create(
                instructions=instructions,
                input_items=next_input,
                tools=openai_tools,
                previous_response_id=previous_id,
            )
            if not response.function_calls:
                if not response.text.strip():
                    raise AppError(ErrorCode.INTERNAL_ERROR)
                result.content = response.text
                return result
            # Independent read-only calls requested in the same turn run concurrently.
            executed = await asyncio.gather(
                *(self._run_call(call, tools) for call in response.function_calls)
            )
            next_input = []
            for call, (output, record) in zip(response.function_calls, executed, strict=True):
                next_input.append(
                    {"type": "function_call_output", "call_id": call.call_id, "output": output}
                )
                if record is not None:
                    result.tool_calls.append(record)
                    if record.status == "success":
                        tool = tools[f"{record.server}__{record.tool}"]
                        found = extract_sources(tool, record.result)
                        result.sources = merge_sources(result.sources, found)
            previous_id = response.id
        raise AppError(ErrorCode.AGENT_ITERATION_LIMIT)

    async def _run_call(
        self, call: FunctionCall, tools: dict[str, RegisteredTool]
    ) -> tuple[str, ToolCallRecord | None]:
        tool = tools.get(call.name)
        if tool is None:  # fail closed: only registered tools execute
            log.warning("model requested unknown tool", extra={"tool": call.name[:100]})
            return _output("error", None, "Unknown tool."), None
        try:
            arguments: Any = json.loads(call.arguments or "{}")
        except ValueError:
            arguments = None
        problem = validate_arguments(tool, arguments)
        if problem is not None:
            outcome = ToolOutcome("error", None, 0, problem)
            safe_args: dict[str, Any] = arguments if isinstance(arguments, dict) else {}
        else:
            outcome = await self._executor.execute(tool, arguments)
            safe_args = arguments
        log.info(
            "tool call",
            extra={
                "server": tool.server,
                "tool": tool.tool_name,
                "status": outcome.status,
                "duration_ms": outcome.duration_ms,
            },
        )
        record = ToolCallRecord(
            tool.server,
            tool.tool_name,
            safe_args,
            outcome.status,
            outcome.result,
            outcome.duration_ms,
        )
        return _output(outcome.status, outcome.result, outcome.error), record


def _output(status: str, data: Any, error: str | None) -> str:
    payload: dict[str, Any] = {"status": status}
    if status == "success":
        payload["data"] = data
    else:
        payload["error"] = error or "The tool failed."
    return json.dumps(payload, ensure_ascii=False, default=str)
