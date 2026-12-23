"""Chat use case: persist the user message, run the agent, persist the answer."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.orchestrator import ChatTurn, Orchestrator
from app.errors import AppError, ErrorCode
from app.logging import get_logger
from app.repositories.chat import ChatRepository
from app.schemas.chat import ChatResponse, MessageOut, Source, ToolCallOut
from app.services.conversations import DEFAULT_TITLE

log = get_logger(__name__)
_TITLE_CHARS = 60


class ChatService:
    def __init__(
        self,
        sessionmaker: async_sessionmaker[AsyncSession],
        orchestrator: Orchestrator,
        context_messages: int,
    ) -> None:
        self._sessionmaker = sessionmaker
        self._orchestrator = orchestrator
        self._context_messages = context_messages

    async def send(
        self, conversation_id: uuid.UUID | None, text: str, language: str | None = None
    ) -> ChatResponse:
        # Short transactions: no database session is held while the agent waits on the network.
        async with self._sessionmaker() as session, session.begin():
            repo = ChatRepository(session)
            if conversation_id is None:
                conversation = await repo.create_conversation(text[:_TITLE_CHARS])
            else:
                found = await repo.get_conversation(conversation_id)
                if found is None:
                    raise AppError(ErrorCode.CONVERSATION_NOT_FOUND)
                conversation = found
            conv_id = conversation.id
            previous = await repo.recent_messages(conv_id, self._context_messages)
            if not previous and conversation.title == DEFAULT_TITLE:
                conversation.title = text[:_TITLE_CHARS]
            history = [ChatTurn(m.role, m.content) for m in previous]
            await repo.add_message(conv_id, "user", text)

        result = await self._orchestrator.run(history, text, language)

        meta: dict[str, Any] = {"sources": result.sources, "iterations": result.iterations}
        async with self._sessionmaker() as session, session.begin():
            repo = ChatRepository(session)
            assistant = await repo.add_message(conv_id, "assistant", result.content, meta)
            for call in result.tool_calls:
                await repo.add_tool_call(
                    assistant.id,
                    server=call.server,
                    tool=call.tool,
                    arguments=call.arguments,
                    result=call.result,
                    status=call.status,
                    duration_ms=call.duration_ms,
                )
            touched = await repo.get_conversation(conv_id)
            if touched is not None:
                await repo.touch(touched)
        log.info(
            "chat completed",
            extra={
                "conversation_id": str(conv_id),
                "iterations": result.iterations,
                "tools": [f"{c.server}.{c.tool}:{c.status}" for c in result.tool_calls],
            },
        )
        return ChatResponse(
            conversation_id=conv_id,
            message=MessageOut(
                id=assistant.id,
                role="assistant",
                content=assistant.content,
                sources=[Source(**s) for s in result.sources],
                created_at=assistant.created_at,
            ),
            tool_calls=[
                ToolCallOut(
                    server=c.server,
                    tool=c.tool,
                    status=c.status,
                    duration_ms=c.duration_ms,
                    result=c.result,
                )
                for c in result.tool_calls
            ],
        )
