import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_MESSAGE_CHARS = 4000


class ChatRequest(BaseModel):
    conversation_id: uuid.UUID | None = None
    message: str = Field(max_length=MAX_MESSAGE_CHARS)
    # Interface language: the reply is written in it. Omitted means "follow the user's message".
    language: Literal["en", "ru", "es"] | None = None

    @field_validator("message")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must not be blank")
        return value


class Source(BaseModel):
    kind: str
    name: str
    url: str


class ToolCallOut(BaseModel):
    server: str
    tool: str
    status: str
    duration_ms: int | None = None
    # Bounded, normalized provider output; the UI renders weather and news cards from it.
    result: Any = None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: str
    content: str
    sources: list[Source] = []
    tool_calls: list[ToolCallOut] = []
    created_at: datetime | None = None


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    message: MessageOut
    tool_calls: list[ToolCallOut]


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]
