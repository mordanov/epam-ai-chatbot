"""OpenAI Responses API behind a small interface so the agent can be tested without network."""

from dataclasses import dataclass, field
from typing import Any, Protocol

import openai
from openai import AsyncOpenAI, omit
from pydantic import SecretStr

from app.errors import AppError, ErrorCode
from app.logging import get_logger

log = get_logger(__name__)


@dataclass(frozen=True)
class FunctionCall:
    call_id: str
    name: str
    arguments: str  # raw JSON text from the model; untrusted


@dataclass(frozen=True)
class LLMResponse:
    id: str
    text: str
    function_calls: list[FunctionCall] = field(default_factory=list)


class LLMClient(Protocol):
    @property
    def model_name(self) -> str: ...

    async def create(
        self,
        *,
        instructions: str,
        input_items: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        previous_response_id: str | None,
    ) -> LLMResponse: ...


class OpenAIResponsesClient:
    def __init__(self, api_key: SecretStr, model: str, timeout: float) -> None:
        self._model = model
        self._client = AsyncOpenAI(api_key=api_key.get_secret_value(), timeout=timeout)

    @property
    def model_name(self) -> str:
        return self._model

    async def create(
        self,
        *,
        instructions: str,
        input_items: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        previous_response_id: str | None,
    ) -> LLMResponse:
        try:
            response = await self._client.responses.create(
                model=self._model,
                instructions=instructions,
                input=input_items,  # type: ignore[arg-type]
                tools=tools or omit,  # type: ignore[arg-type]
                previous_response_id=previous_response_id or omit,
                store=True,  # required so function_call_output can reference previous_response_id
            )
        except openai.OpenAIError as exc:
            log.error("openai request failed", extra={"error": type(exc).__name__})
            raise AppError(ErrorCode.OPENAI_UNAVAILABLE) from exc
        calls = [
            FunctionCall(item.call_id, item.name, item.arguments)
            for item in response.output
            if item.type == "function_call"
        ]
        return LLMResponse(response.id, response.output_text, calls)
