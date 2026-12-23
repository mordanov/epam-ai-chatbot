"""The only module that reads environment variables (D-06)."""

from enum import StrEnum
from functools import lru_cache
from typing import Annotated
from urllib.parse import quote

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Environment = Environment.DEVELOPMENT
    log_level: str = "INFO"
    cors_origins: list[str] = []  # JSON list; explicit origins only (D-46)

    # OpenAI: no defaults, a missing value stops startup.
    openai_api_key: SecretStr
    openai_model: str = Field(min_length=1)

    # MCP providers. An empty URL disables the provider.
    weather_mcp_url: str | None = None
    news_mcp_url: str | None = None
    weather_mcp_tool_allowlist: Annotated[list[str], NoDecode] = []  # empty = all tools
    news_mcp_tool_allowlist: Annotated[list[str], NoDecode] = []
    mcp_connect_timeout_seconds: float = 10.0
    mcp_reconnect_seconds: float = 30.0

    # PostgreSQL
    database_url: SecretStr | None = None  # full URL override (tests, Alembic)
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_db: str = "agentic_ai_chatbot"
    postgres_user: str = "agentic_ai_chatbot"
    postgres_password: SecretStr | None = None

    # Agent
    agent_max_iterations: int = Field(default=5, ge=1, le=20)
    agent_timeout_seconds: float = Field(default=60.0, gt=0)
    agent_context_messages: int = Field(default=20, ge=1)
    mcp_tool_timeout_seconds: float = Field(default=20.0, gt=0)
    mcp_tool_result_max_bytes: int = Field(default=50_000, ge=1_000)

    # Evaluation
    evaluation_dataset: str = "evaluation/datasets/baseline-v1.json"
    evaluation_fixtures: str = "evaluation/fixtures/baseline-v1-decisions.json"
    evaluation_discovery: str = "evaluation/fixtures/tool-discovery.json"
    evaluation_groundedness_file: str = "evaluation/groundedness-reviews.json"
    evaluation_run_cooldown_seconds: float = Field(default=60.0, ge=0)

    @field_validator("weather_mcp_url", "news_mcp_url", mode="before")
    @classmethod
    def _empty_url_disables_provider(cls, value: object) -> object:
        return value or None

    @field_validator("weather_mcp_tool_allowlist", "news_mcp_tool_allowlist", mode="before")
    @classmethod
    def _split_csv(cls, value: object) -> object:
        if isinstance(value, str) and not value.lstrip().startswith("["):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @model_validator(mode="after")
    def _require_database(self) -> "Settings":
        if self.database_url is None and self.postgres_password is None:
            raise ValueError("set DATABASE_URL or POSTGRES_PASSWORD")
        return self

    def get_database_url(self) -> str:
        if self.database_url is not None:
            return self.database_url.get_secret_value()
        assert self.postgres_password is not None  # noqa: S101 - guarded by the validator
        password = quote(self.postgres_password.get_secret_value(), safe="")
        return (
            f"postgresql+asyncpg://{quote(self.postgres_user, safe='')}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # required fields come from the environment
