"""Owns all MCP providers and exposes the registry and executor used by the agent."""

import time
from typing import Any

from app.agent.tool_adapter import build_registered_tool
from app.agent.tool_registry import RegisteredTool, ToolOutcome, ToolStatus
from app.config import Settings
from app.logging import get_logger
from app.mcp.errors import ProviderUnavailableError, ToolExecutionError, ToolTimeoutError
from app.mcp.provider import McpProvider

log = get_logger(__name__)
SERVERS = ("weather", "news")
_REFRESH_SECONDS = 300.0


class McpManager:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._providers: dict[str, McpProvider] = {}
        for name, url, allow in (
            ("weather", settings.weather_mcp_url, settings.weather_mcp_tool_allowlist),
            ("news", settings.news_mcp_url, settings.news_mcp_tool_allowlist),
        ):
            if url:
                self._providers[name] = McpProvider(
                    name,
                    url,
                    allowlist=allow,
                    connect_timeout=settings.mcp_connect_timeout_seconds,
                    reconnect_seconds=settings.mcp_reconnect_seconds,
                    refresh_seconds=_REFRESH_SECONDS,
                )

    async def start(self) -> None:
        for provider in self._providers.values():
            await provider.start(self._settings.mcp_connect_timeout_seconds)

    async def stop(self) -> None:
        for provider in self._providers.values():
            await provider.stop()

    # ToolRegistry
    def tools(self) -> list[RegisteredTool]:
        registered: list[RegisteredTool] = []
        for name, provider in self._providers.items():
            for tool in provider.tools:
                item = build_registered_tool(name, tool.name, tool.description, tool.input_schema)
                if item is not None:
                    registered.append(item)
        return registered

    def unavailable_servers(self) -> list[str]:
        return [s for s in SERVERS if s not in self._providers or not self._providers[s].available]

    def status(self) -> dict[str, str]:
        return {
            s: "available"
            if s in self._providers and self._providers[s].available
            else "unavailable"
            for s in SERVERS
        }

    # ToolExecutor
    async def execute(self, tool: RegisteredTool, arguments: dict[str, Any]) -> ToolOutcome:
        started = time.monotonic()
        provider = self._providers.get(tool.server)
        status: ToolStatus = "error"
        result, error = None, None
        try:
            if provider is None:
                raise ProviderUnavailableError(tool.server)
            result = await provider.call_tool(
                tool.tool_name,
                arguments,
                limit_seconds=self._settings.mcp_tool_timeout_seconds,
                max_bytes=self._settings.mcp_tool_result_max_bytes,
            )
            status = "success"
        except ToolTimeoutError:
            status, error = "timeout", "The tool call timed out."
        except ProviderUnavailableError:
            error = "The data provider is currently unavailable."
        except ToolExecutionError as exc:
            error = str(exc)
        return ToolOutcome(status, result, int((time.monotonic() - started) * 1000), error)
