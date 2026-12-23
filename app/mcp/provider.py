"""One MCP provider: a background task owns the session and reconnects after failures.

The streamable-HTTP client uses anyio cancel scopes, so the session must be entered and
exited by the same task. Other tasks only call `call_tool` on the live session.
"""

import asyncio
import contextlib
from dataclasses import dataclass
from typing import Any

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import ConnectionClosedError, SessionNotFoundError

from app.logging import get_logger
from app.mcp.errors import ProviderUnavailableError, ToolExecutionError, ToolTimeoutError
from app.mcp.results import normalize_result

log = get_logger(__name__)

_CONNECTION_ERRORS = (ConnectionClosedError, SessionNotFoundError, httpx.TransportError, OSError)


@dataclass(frozen=True)
class DiscoveredTool:
    name: str
    description: str
    input_schema: dict[str, Any]


class McpProvider:
    def __init__(
        self,
        name: str,
        url: str,
        *,
        allowlist: list[str],
        connect_timeout: float,
        reconnect_seconds: float,
        refresh_seconds: float,
    ) -> None:
        self.name = name
        self.url = url
        self._allowlist = set(allowlist)
        self._connect_timeout = connect_timeout
        self._reconnect_seconds = reconnect_seconds
        self._refresh_seconds = refresh_seconds
        self._session: ClientSession | None = None
        self._tools: list[DiscoveredTool] = []
        self._task: asyncio.Task[None] | None = None
        self._stop = asyncio.Event()
        self._wakeup = asyncio.Event()  # set on stop or when a call finds the session broken
        self._first_attempt = asyncio.Event()
        self.last_error: str | None = None

    @property
    def available(self) -> bool:
        return self._session is not None

    @property
    def tools(self) -> list[DiscoveredTool]:
        return list(self._tools) if self.available else []

    async def start(self, wait_seconds: float) -> None:
        self._task = asyncio.create_task(self._run(), name=f"mcp-{self.name}")
        try:
            await asyncio.wait_for(self._first_attempt.wait(), wait_seconds)
        except TimeoutError:
            log.warning("mcp provider still connecting", extra={"provider": self.name})

    async def stop(self) -> None:
        self._stop.set()
        self._wakeup.set()
        if self._task is not None:
            try:
                await asyncio.wait_for(self._task, 5)
            except (TimeoutError, asyncio.CancelledError, Exception):
                self._task.cancel()

    async def call_tool(
        self, tool: str, arguments: dict[str, Any], *, limit_seconds: float, max_bytes: int
    ) -> Any:
        session = self._session
        if session is None:
            raise ProviderUnavailableError(self.name)
        try:
            async with asyncio.timeout(limit_seconds):
                result = await session.call_tool(tool, arguments)
        except TimeoutError as exc:
            raise ToolTimeoutError(tool) from exc
        except _CONNECTION_ERRORS as exc:
            self._mark_broken(exc)
            raise ProviderUnavailableError(self.name) from exc
        except Exception as exc:
            log.warning(
                "mcp tool call failed",
                extra={"provider": self.name, "tool": tool, "error": type(exc).__name__},
            )
            raise ToolExecutionError("The tool call failed.") from exc
        value = normalize_result(result, max_bytes)
        if result.is_error:
            raise ToolExecutionError(str(value)[:500])
        return value

    def _mark_broken(self, exc: BaseException) -> None:
        self.last_error = type(exc).__name__
        self._session = None
        self._wakeup.set()

    def _select(self, tools: list[Any]) -> list[DiscoveredTool]:
        found = [
            DiscoveredTool(t.name, t.description or "", dict(t.input_schema))
            for t in tools
            if not self._allowlist or t.name in self._allowlist
        ]
        return found

    async def _run(self) -> None:
        while not self._stop.is_set():
            try:
                await self._serve()
            except Exception as exc:
                self.last_error = type(exc).__name__
                log.warning(
                    "mcp provider connection failed",
                    extra={"provider": self.name, "error": self.last_error},
                )
            self._session = None
            self._first_attempt.set()
            if self._stop.is_set():
                break
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._stop.wait(), self._reconnect_seconds)

    async def _serve(self) -> None:
        async with (
            streamable_http_client(self.url) as streams,
            ClientSession(streams[0], streams[1]) as session,
        ):
            async with asyncio.timeout(self._connect_timeout):
                await session.initialize()
                listed = await session.list_tools()
            self._tools = self._select(listed.tools)
            self._session = session
            self.last_error = None
            self._wakeup.clear()
            self._first_attempt.set()
            log.info(
                "mcp provider ready",
                extra={"provider": self.name, "tools": [t.name for t in self._tools]},
            )
            while not self._stop.is_set() and self._session is not None:
                try:
                    await asyncio.wait_for(self._wakeup.wait(), self._refresh_seconds)
                except TimeoutError:
                    async with asyncio.timeout(self._connect_timeout):
                        listed = await session.list_tools()  # bounded tool cache lifetime
                    self._tools = self._select(listed.tools)
