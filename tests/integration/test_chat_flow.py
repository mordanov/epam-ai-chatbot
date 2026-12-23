import uuid

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.llm import LLMResponse
from app.agent.orchestrator import Orchestrator
from app.agent.tool_registry import ToolOutcome
from app.main import create_app
from app.models import Message, ToolCall
from app.services.chat import ChatService
from tests.integration.conftest import needs_db
from tests.unit.helpers import FakeExecutor, FakeRegistry, ScriptedLLM, call, make_tools

pytestmark = [pytest.mark.integration, needs_db]

NEWS_RESULT = {"articles": [{"title": "Story", "url": "https://example.com/story"}]}


def make_client(
    db: async_sessionmaker[AsyncSession], llm: ScriptedLLM, executor: FakeExecutor
) -> httpx.AsyncClient:
    app = create_app()
    orchestrator = Orchestrator(
        llm, FakeRegistry(make_tools()), executor, max_iterations=5, timeout_seconds=5
    )
    app.state.chat_service = ChatService(db, orchestrator, context_messages=20)
    app.state.mcp = None
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


async def test_chat_persists_everything_and_returns_sources(
    db: async_sessionmaker[AsyncSession],
) -> None:
    llm = ScriptedLLM(
        LLMResponse("r1", "", [call("c1", "news__search_news", {"query": "openai"})]),
        LLMResponse("r2", "Here is the story."),
    )
    executor = FakeExecutor({"news__search_news": ToolOutcome("success", NEWS_RESULT, 11)})
    async with make_client(db, llm, executor) as client:
        response = await client.post("/api/v1/chat", json={"message": "Latest news about OpenAI"})
        assert response.status_code == 200
        body = response.json()
        assert body["message"]["content"] == "Here is the story."
        assert body["message"]["sources"] == [
            {"kind": "news", "name": "Story", "url": "https://example.com/story"}
        ]
        assert body["tool_calls"] == [
            {
                "server": "news",
                "tool": "search_news",
                "status": "success",
                "duration_ms": 11,
                "result": NEWS_RESULT,
            }
        ]
        conversation_id = body["conversation_id"]

        detail = (await client.get(f"/api/v1/conversations/{conversation_id}")).json()
        assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]
        assert detail["title"] == "Latest news about OpenAI"
        assert detail["messages"][1]["sources"][0]["url"] == "https://example.com/story"
        # Reopening a conversation returns the same tool results the live answer had.
        assert detail["messages"][1]["tool_calls"] == body["tool_calls"]
        assert detail["messages"][0]["tool_calls"] == []

    async with db() as session:
        call_row = (await session.scalars(select(ToolCall))).one()
        assert (call_row.server_name, call_row.tool_name, call_row.status) == (
            "news",
            "search_news",
            "success",
        )
        assert call_row.arguments == {"query": "openai"} and call_row.duration_ms == 11
        assistant = await session.get(Message, call_row.message_id)
        assert assistant is not None and assistant.role == "assistant"
        assert assistant.created_at.tzinfo is not None  # timezone-aware UTC


async def test_follow_up_includes_persisted_context(db: async_sessionmaker[AsyncSession]) -> None:
    llm = ScriptedLLM(LLMResponse("r1", "Answer one."), LLMResponse("r2", "Answer two."))
    async with make_client(db, llm, FakeExecutor()) as client:
        first = (await client.post("/api/v1/chat", json={"message": "first"})).json()
        await client.post(
            "/api/v1/chat", json={"conversation_id": first["conversation_id"], "message": "second"}
        )
    sent = [(i["role"], i["content"]) for i in llm.requests[1]["input"]]
    assert sent == [("user", "first"), ("assistant", "Answer one."), ("user", "second")]


async def test_language_is_used_for_new_replies_and_old_messages_stay(
    db: async_sessionmaker[AsyncSession],
) -> None:
    llm = ScriptedLLM(LLMResponse("r1", "Hello."), LLMResponse("r2", "Hola."))
    async with make_client(db, llm, FakeExecutor()) as client:
        first = (await client.post("/api/v1/chat", json={"message": "hi", "language": "en"})).json()
        cid = first["conversation_id"]
        await client.post(
            "/api/v1/chat", json={"conversation_id": cid, "message": "hi", "language": "es"}
        )
        bad = await client.post("/api/v1/chat", json={"message": "hi", "language": "de"})
        stored = (await client.get(f"/api/v1/conversations/{cid}")).json()["messages"]
    assert "Spanish" in llm.requests[1]["instructions"]
    assert "English" in llm.requests[0]["instructions"]
    assert stored[1]["content"] == "Hello." and stored[3]["content"] == "Hola."
    assert bad.status_code == 422


async def test_conversation_lifecycle_and_cascade(db: async_sessionmaker[AsyncSession]) -> None:
    llm = ScriptedLLM(
        LLMResponse("r1", "", [call("c1", "news__search_news", {"query": "x"})]),
        LLMResponse("r2", "ok"),
    )
    async with make_client(db, llm, FakeExecutor()) as client:
        created = await client.post("/api/v1/conversations")
        assert created.status_code == 201 and created.json()["title"] == "New conversation"
        cid = created.json()["id"]
        sent = await client.post(
            "/api/v1/chat", json={"conversation_id": cid, "message": "hello x"}
        )
        assert sent.status_code == 200
        assert (await client.get(f"/api/v1/conversations/{cid}")).json()["title"] == "hello x"
        assert [c["id"] for c in (await client.get("/api/v1/conversations")).json()] == [cid]
        assert (await client.delete(f"/api/v1/conversations/{cid}")).status_code == 204
        assert (await client.get(f"/api/v1/conversations/{cid}")).status_code == 404
        assert (await client.delete(f"/api/v1/conversations/{cid}")).status_code == 404
    async with db() as session:
        for model in (Message, ToolCall):
            assert await session.scalar(select(func.count()).select_from(model)) == 0


async def test_error_payloads_are_stable_and_leak_nothing(
    db: async_sessionmaker[AsyncSession],
) -> None:
    async with make_client(db, ScriptedLLM(), FakeExecutor()) as client:
        blank = await client.post("/api/v1/chat", json={"message": "   "})
        assert blank.status_code == 422
        assert blank.json()["error"]["code"] == "INVALID_REQUEST"
        unknown = await client.post(
            "/api/v1/chat", json={"conversation_id": str(uuid.uuid4()), "message": "hi"}
        )
        assert unknown.status_code == 404
        assert unknown.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"
        bad_id = await client.get("/api/v1/conversations/not-a-uuid")
        assert bad_id.json()["error"]["code"] == "INVALID_REQUEST"
        too_long = await client.post("/api/v1/chat", json={"message": "x" * 5000})
        assert too_long.status_code == 422


async def test_agent_failure_returns_code_and_keeps_user_message(
    db: async_sessionmaker[AsyncSession],
) -> None:
    looping = [
        LLMResponse(f"r{i}", "", [call(f"c{i}", "news__search_news", {"query": "x"})])
        for i in range(5)
    ]
    async with make_client(db, ScriptedLLM(*looping), FakeExecutor()) as client:
        response = await client.post("/api/v1/chat", json={"message": "loop forever"})
        assert response.status_code == 504
        assert response.json()["error"]["code"] == "AGENT_ITERATION_LIMIT"
        assert "Traceback" not in response.text
    async with db() as session:
        roles = [m.role for m in (await session.scalars(select(Message))).all()]
        assert roles == ["user"]
