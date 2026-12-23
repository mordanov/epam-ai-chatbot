"""Real PostgreSQL only (D-12). Set TEST_DATABASE_URL to a database whose name ends with _test."""

from collections.abc import AsyncIterator, Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import get_sessionmaker
from tests.conftest import TEST_DATABASE_URL

DB_OK = TEST_DATABASE_URL.rsplit("/", 1)[-1].endswith("_test")
needs_db = pytest.mark.skipif(
    not DB_OK, reason="TEST_DATABASE_URL is unset or its database name does not end with _test"
)
TABLES = (
    "evaluation_results, evaluation_runs, evaluation_cases, evaluation_datasets, "
    "tool_calls, messages, conversations"
)


def alembic_config() -> Config:
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", TEST_DATABASE_URL.replace("%", "%%"))
    return cfg


@pytest.fixture(scope="session")
def migrated() -> Iterator[None]:
    if not DB_OK:
        pytest.skip("no test database")
    cfg = alembic_config()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield
    command.downgrade(cfg, "base")


@pytest.fixture
async def db(migrated: None) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    sessionmaker = get_sessionmaker()
    yield sessionmaker
    async with sessionmaker() as session, session.begin():
        await session.execute(text(f"TRUNCATE {TABLES} CASCADE"))
