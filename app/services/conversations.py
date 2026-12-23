import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import AppError, ErrorCode
from app.repositories.chat import ChatRepository
from app.schemas.chat import (
    ConversationDetail,
    ConversationOut,
    MessageOut,
    Source,
    ToolCallOut,
)

DEFAULT_TITLE = "New conversation"


class ConversationService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = ChatRepository(session)

    async def list(self) -> list[ConversationOut]:
        items = await self._repo.list_conversations()
        return [ConversationOut.model_validate(c) for c in items]

    async def create(self) -> ConversationOut:
        conversation = await self._repo.create_conversation(DEFAULT_TITLE)
        await self._session.commit()
        return ConversationOut.model_validate(conversation)

    async def get(self, conversation_id: uuid.UUID) -> ConversationDetail:
        conversation = await self._repo.get_conversation(conversation_id)
        if conversation is None:
            raise AppError(ErrorCode.CONVERSATION_NOT_FOUND)
        messages = await self._repo.all_messages(conversation_id)
        return ConversationDetail(
            **ConversationOut.model_validate(conversation).model_dump(),
            messages=[
                MessageOut(
                    id=m.id,
                    role=m.role,
                    content=m.content,
                    sources=[Source(**s) for s in m.meta.get("sources", [])],
                    tool_calls=[
                        ToolCallOut(
                            server=t.server_name,
                            tool=t.tool_name,
                            status=t.status,
                            duration_ms=t.duration_ms,
                            result=t.result,
                        )
                        for t in m.tool_calls
                    ],
                    created_at=m.created_at,
                )
                for m in messages
            ],
        )

    async def delete(self, conversation_id: uuid.UUID) -> None:
        if not await self._repo.delete_conversation(conversation_id):
            raise AppError(ErrorCode.CONVERSATION_NOT_FOUND)
        await self._session.commit()
