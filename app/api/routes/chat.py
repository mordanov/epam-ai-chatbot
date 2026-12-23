import uuid

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_chat_service, get_conversation_service
from app.schemas.chat import ChatRequest, ChatResponse, ConversationDetail, ConversationOut
from app.services.chat import ChatService
from app.services.conversations import ConversationService

router = APIRouter(prefix="/api/v1", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, service: ChatService = Depends(get_chat_service)) -> ChatResponse:
    return await service.send(body.conversation_id, body.message, body.language)


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(
    service: ConversationService = Depends(get_conversation_service),
) -> list[ConversationOut]:
    return await service.list()


@router.post("/conversations", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    service: ConversationService = Depends(get_conversation_service),
) -> ConversationOut:
    return await service.create()


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: uuid.UUID, service: ConversationService = Depends(get_conversation_service)
) -> ConversationDetail:
    return await service.get(conversation_id)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: uuid.UUID, service: ConversationService = Depends(get_conversation_service)
) -> Response:
    await service.delete(conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
