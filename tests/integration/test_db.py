import asyncio

import pytest
from alembic import command
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import alembic_config, needs_db

pytestmark = [pytest.mark.integration, needs_db]


async def test_models_match_migrations(migrated: None) -> None:
    await asyncio.to_thread(
        command.check, alembic_config()
    )  # fails when a model differs from the migration (D-14)


async def test_downgrade_and_upgrade_roundtrip(migrated: None) -> None:
    cfg = alembic_config()
    await asyncio.to_thread(command.downgrade, cfg, "base")
    await asyncio.to_thread(command.upgrade, cfg, "head")


async def test_expected_tables_and_constraints(db: async_sessionmaker[AsyncSession]) -> None:
    async with db() as session:
        tables = {
            r[0]
            for r in await session.execute(
                text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
            )
        }
        assert {
            "conversations",
            "messages",
            "tool_calls",
            "evaluation_datasets",
            "evaluation_cases",
            "evaluation_runs",
            "evaluation_results",
        } <= tables
        with pytest.raises(Exception, match="ck_messages_role"):
            await session.execute(
                text("INSERT INTO conversations (id, title) VALUES (gen_random_uuid(), 't')")
            )
            await session.execute(
                text(
                    "INSERT INTO messages (id, conversation_id, role, content) "
                    "SELECT gen_random_uuid(), id, 'system', 'x' FROM conversations"
                )
            )
