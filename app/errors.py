"""Stable machine error codes (D-09, SRS section 10).

The payload shape is {"error": {"code": ..., "message": ...}}. Messages are fixed text:
exception details never reach the client.
"""

from enum import StrEnum

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging import get_logger

log = get_logger(__name__)


class ErrorCode(StrEnum):
    INVALID_REQUEST = "INVALID_REQUEST"
    CONVERSATION_NOT_FOUND = "CONVERSATION_NOT_FOUND"
    OPENAI_UNAVAILABLE = "OPENAI_UNAVAILABLE"
    MCP_PROVIDER_UNAVAILABLE = "MCP_PROVIDER_UNAVAILABLE"
    MCP_TOOL_FAILED = "MCP_TOOL_FAILED"
    AGENT_ITERATION_LIMIT = "AGENT_ITERATION_LIMIT"
    REQUEST_TIMEOUT = "REQUEST_TIMEOUT"
    NOT_FOUND = "NOT_FOUND"
    EVALUATION_BUSY = "EVALUATION_BUSY"
    INTERNAL_ERROR = "INTERNAL_ERROR"


_MESSAGES: dict[ErrorCode, str] = {
    ErrorCode.INVALID_REQUEST: "The request is not valid.",
    ErrorCode.CONVERSATION_NOT_FOUND: "The conversation was not found.",
    ErrorCode.OPENAI_UNAVAILABLE: "The language model is temporarily unavailable.",
    ErrorCode.MCP_PROVIDER_UNAVAILABLE: "Live data is temporarily unavailable.",
    ErrorCode.MCP_TOOL_FAILED: "A data tool failed to return a result.",
    ErrorCode.AGENT_ITERATION_LIMIT: "The assistant could not finish within its step limit.",
    ErrorCode.REQUEST_TIMEOUT: "The request took too long and was stopped.",
    ErrorCode.NOT_FOUND: "The resource was not found.",
    ErrorCode.EVALUATION_BUSY: "An evaluation is already running or has just finished.",
    ErrorCode.INTERNAL_ERROR: "An internal error occurred.",
}

_STATUS: dict[ErrorCode, int] = {
    ErrorCode.INVALID_REQUEST: 422,
    ErrorCode.CONVERSATION_NOT_FOUND: 404,
    ErrorCode.OPENAI_UNAVAILABLE: 502,
    ErrorCode.MCP_PROVIDER_UNAVAILABLE: 503,
    ErrorCode.MCP_TOOL_FAILED: 502,
    ErrorCode.AGENT_ITERATION_LIMIT: 504,
    ErrorCode.REQUEST_TIMEOUT: 504,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.EVALUATION_BUSY: 409,
    ErrorCode.INTERNAL_ERROR: 500,
}


class AppError(Exception):
    """Raise from services; the API layer converts it to the error payload."""

    def __init__(self, code: ErrorCode) -> None:
        super().__init__(code.value)
        self.code = code

    @property
    def status_code(self) -> int:
        return _STATUS[self.code]


def error_body(code: ErrorCode) -> dict[str, dict[str, str]]:
    return {"error": {"code": code.value, "message": _MESSAGES[code]}}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(error_body(exc.code), status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, __: RequestValidationError) -> JSONResponse:
        code = ErrorCode.INVALID_REQUEST
        return JSONResponse(error_body(code), status_code=_STATUS[code])

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = ErrorCode.NOT_FOUND if exc.status_code == 404 else ErrorCode.INVALID_REQUEST
        return JSONResponse(error_body(code), status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        # Log with the request id; never echo exception text to users.
        log.error("unhandled exception", exc_info=exc)
        code = ErrorCode.INTERNAL_ERROR
        return JSONResponse(error_body(code), status_code=_STATUS[code])
