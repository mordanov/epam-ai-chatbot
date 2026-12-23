from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.mcp.manager import McpManager
from app.services.chat import ChatService
from app.services.conversations import ConversationService
from app.services.evaluations import EvaluationQueryService


def get_chat_service(request: Request) -> ChatService:
    service: ChatService = request.app.state.chat_service
    return service


def get_mcp_manager(request: Request) -> McpManager | None:
    manager: McpManager | None = getattr(request.app.state, "mcp", None)
    return manager


def get_conversation_service(session: AsyncSession = Depends(get_session)) -> ConversationService:
    return ConversationService(session)


def get_evaluation_service(session: AsyncSession = Depends(get_session)) -> EvaluationQueryService:
    return EvaluationQueryService(session)
