import re
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import RequestResponseEndpoint

from app.agent.llm import OpenAIResponsesClient
from app.agent.orchestrator import Orchestrator
from app.api import health
from app.api.routes import chat, evaluations
from app.config import get_settings
from app.db import dispose, get_sessionmaker
from app.errors import register_error_handlers
from app.logging import configure_logging, get_logger, request_id_var
from app.mcp.manager import McpManager
from app.services.chat import ChatService
from app.services.evaluation_runs import EvaluationRunService

_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    manager = McpManager(settings)
    await manager.start()  # provider failures are logged and do not stop startup (FR-08)
    llm = OpenAIResponsesClient(
        settings.openai_api_key, settings.openai_model, settings.agent_timeout_seconds
    )
    orchestrator = Orchestrator(
        llm,
        manager,
        manager,
        max_iterations=settings.agent_max_iterations,
        timeout_seconds=settings.agent_timeout_seconds,
    )
    app.state.mcp = manager
    app.state.evaluation_runs = EvaluationRunService(get_sessionmaker(), settings)
    app.state.chat_service = ChatService(
        get_sessionmaker(), orchestrator, settings.agent_context_messages
    )
    log.info("startup", extra={"providers": manager.status(), "model": settings.openai_model})
    yield
    await manager.stop()
    await dispose()
    log.info("shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(title="agentic-ai-epam-chatbot", lifespan=lifespan)

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "DELETE"],
            allow_headers=["Content-Type", "X-Request-ID"],
        )

    @app.middleware("http")
    async def request_id_middleware(
        request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        incoming = request.headers.get("X-Request-ID", "")
        rid = incoming if _REQUEST_ID.match(incoming) else uuid.uuid4().hex
        token = request_id_var.set(rid)
        try:
            response = await call_next(request)
        finally:
            request_id_var.reset(token)
        response.headers["X-Request-ID"] = rid
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(chat.router)
    app.include_router(evaluations.router)
    return app
