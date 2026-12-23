import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Conversation, Message, ToolCall


class ChatRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def create_conversation(self, title: str) -> Conversation:
        conversation = Conversation(title=title[:255])
        self._s.add(conversation)
        await self._s.flush()
        await self._s.refresh(conversation)
        return conversation

    async def get_conversation(self, conversation_id: uuid.UUID) -> Conversation | None:
        return await self._s.get(Conversation, conversation_id)

    async def list_conversations(self, limit: int = 100) -> list[Conversation]:
        stmt = select(Conversation).order_by(Conversation.updated_at.desc()).limit(limit)
        return list((await self._s.scalars(stmt)).all())

    async def delete_conversation(self, conversation_id: uuid.UUID) -> bool:
        result = await self._s.execute(
            delete(Conversation)
            .where(Conversation.id == conversation_id)
            .returning(Conversation.id)
        )
        return result.first() is not None

    async def touch(self, conversation: Conversation) -> None:
        conversation.updated_at = datetime.now(UTC)
        await self._s.flush()

    async def add_message(
        self,
        conversation_id: uuid.UUID,
        role: str,
        content: str,
        meta: dict[str, Any] | None = None,
    ) -> Message:
        message = Message(
            conversation_id=conversation_id, role=role, content=content, meta=meta or {}
        )
        self._s.add(message)
        await self._s.flush()
        await self._s.refresh(message)
        return message

    async def add_tool_call(
        self,
        message_id: uuid.UUID,
        *,
        server: str,
        tool: str,
        arguments: dict[str, Any],
        result: Any,
        status: str,
        duration_ms: int,
    ) -> ToolCall:
        call = ToolCall(
            message_id=message_id,
            server_name=server,
            tool_name=tool,
            arguments=arguments,
            result=result,
            status=status,
            duration_ms=duration_ms,
        )
        self._s.add(call)
        await self._s.flush()
        return call

    async def recent_messages(self, conversation_id: uuid.UUID, limit: int) -> list[Message]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc(), Message.id)
            .limit(limit)
        )
        return list(reversed((await self._s.scalars(stmt)).all()))

    async def all_messages(self, conversation_id: uuid.UUID) -> list[Message]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .options(selectinload(Message.tool_calls))
            .order_by(Message.created_at, Message.id)
        )
        return list((await self._s.scalars(stmt)).all())
