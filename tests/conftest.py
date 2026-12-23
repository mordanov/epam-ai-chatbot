import os
from collections.abc import AsyncIterator, Iterator

import httpx
import pytest

from app.config import get_settings
from app.db import dispose, get_engine, get_sessionmaker
from app.main import create_app

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "")
DEFAULT_DB = "postgresql+asyncpg://u:p@localhost:5432/x_test"


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-real")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("DATABASE_URL", TEST_DATABASE_URL or DEFAULT_DB)
    monkeypatch.setenv("WEATHER_MCP_URL", "")
    monkeypatch.setenv("NEWS_MCP_URL", "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
async def _reset_db_singletons() -> AsyncIterator[None]:
    """The engine is cached per process but each test has its own event loop."""
    yield
    if get_engine.cache_info().currsize:
        await dispose()
    get_engine.cache_clear()
    get_sessionmaker.cache_clear()


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_app(), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
