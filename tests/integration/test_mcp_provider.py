"""Real MCP traffic: the news_mcp server runs in-process and is called through the MCP SDK."""

import asyncio
import socket
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
import uvicorn

from app.agent.tool_registry import RegisteredTool
from app.config import Settings, get_settings
from app.mcp.errors import ProviderUnavailableError, ToolExecutionError
from app.mcp.manager import McpManager
from app.mcp.provider import McpProvider
from news_mcp import server as news_server

pytestmark = pytest.mark.integration

FEED = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Hello - Wire</title><link>https://example.com/hello</link>
<pubDate>Tue, 22 Dec 2026 05:43:45 GMT</pubDate><source url="https://w.example">Wire</source></item>
</channel></rss>"""


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@asynccontextmanager
async def serve(port: int) -> AsyncIterator[None]:
    app = news_server.mcp.streamable_http_app(stateless_http=True)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    task = asyncio.create_task(server.serve())
    while not server.started:  # noqa: ASYNC110 - uvicorn exposes no startup event
        await asyncio.sleep(0.02)
    try:
        yield
    finally:
        server.should_exit = True
        await task


def provider(port: int, **kw: object) -> McpProvider:
    return McpProvider(
        "news",
        f"http://127.0.0.1:{port}/mcp",
        allowlist=kw.get("allowlist", []),  # type: ignore[arg-type]
        connect_timeout=5,
        reconnect_seconds=float(kw.get("reconnect", 0.2)),  # type: ignore[arg-type]
        refresh_seconds=60,
    )


@pytest.fixture(autouse=True)
def fake_feed(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fetch(url: str) -> str:
        return FEED

    monkeypatch.setattr(news_server, "_fetch", fetch)


async def test_discovers_tools_and_calls_one() -> None:
    port = free_port()
    async with serve(port):
        p = provider(port)
        await p.start(5)
        try:
            assert p.available
            assert {t.name for t in p.tools} == {"search_news", "get_top_headlines"}
            schema = next(t for t in p.tools if t.name == "search_news").input_schema
            assert schema["required"] == ["query"]
            result = await p.call_tool(
                "search_news", {"query": "x"}, limit_seconds=5, max_bytes=50_000
            )
            assert result["articles"][0] == {
                "title": "Hello",
                "url": "https://example.com/hello",
                "source": "Wire",
                "published_at": "2026-12-22T05:43:45+00:00",
            }
        finally:
            await p.stop()


async def test_allowlist_filters_discovered_tools() -> None:
    port = free_port()
    async with serve(port):
        p = provider(port, allowlist=["get_top_headlines"])
        await p.start(5)
        try:
            assert [t.name for t in p.tools] == ["get_top_headlines"]
        finally:
            await p.stop()


async def test_tool_error_is_not_a_connection_failure() -> None:
    port = free_port()
    async with serve(port):
        p = provider(port)
        await p.start(5)
        try:
            with pytest.raises(ToolExecutionError):
                await p.call_tool("search_news", {"query": ""}, limit_seconds=5, max_bytes=50_000)
            assert p.available
        finally:
            await p.stop()


async def test_unreachable_provider_is_unavailable_without_blocking_startup() -> None:
    p = provider(free_port())
    await p.start(5)
    try:
        assert not p.available and p.tools == [] and p.last_error is not None
        with pytest.raises(ProviderUnavailableError):
            await p.call_tool("search_news", {"query": "x"}, limit_seconds=1, max_bytes=1000)
    finally:
        await p.stop()


async def test_provider_reconnects_after_outage() -> None:
    port = free_port()
    p = provider(port, reconnect=0.2)
    await p.start(1)  # nothing is listening yet
    try:
        assert not p.available
        async with serve(port):
            for _ in range(100):
                if p.available:
                    break
                await asyncio.sleep(0.1)
            assert p.available
    finally:
        await p.stop()


async def test_manager_exposes_namespaced_tools_and_executes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    port = free_port()
    async with serve(port):
        monkeypatch.setenv("NEWS_MCP_URL", f"http://127.0.0.1:{port}/mcp")
        get_settings.cache_clear()
        settings = Settings(_env_file=None)
        manager = McpManager(settings)
        await manager.start()
        try:
            names = {t.name for t in manager.tools()}
            assert names == {"news__search_news", "news__get_top_headlines"}
            assert manager.unavailable_servers() == ["weather"]
            assert manager.status() == {"weather": "unavailable", "news": "available"}
            tool: RegisteredTool = next(t for t in manager.tools() if t.tool_name == "search_news")
            ok = await manager.execute(tool, {"query": "x"})
            assert ok.status == "success" and ok.result["count"] == 1
            bad = await manager.execute(tool, {"query": ""})
            assert bad.status == "error" and bad.error
        finally:
            await manager.stop()
