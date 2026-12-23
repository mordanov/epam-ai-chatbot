import pytest
from pydantic import ValidationError

from app.config import Settings

pytestmark = pytest.mark.unit


def test_openai_key_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_openai_model_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_MODEL", "")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_database_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_database_url_is_built_and_quoted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss/word")
    url = Settings(_env_file=None).get_database_url()
    assert (
        url
        == "postgresql+asyncpg://agentic_ai_chatbot:p%40ss%2Fword@postgres:5432/agentic_ai_chatbot"
    )


def test_empty_mcp_url_disables_provider() -> None:
    assert Settings(_env_file=None).weather_mcp_url is None


def test_allowlist_accepts_csv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEATHER_MCP_TOOL_ALLOWLIST", "a, b ,")
    assert Settings(_env_file=None).weather_mcp_tool_allowlist == ["a", "b"]


def test_secrets_are_redacted_in_repr() -> None:
    assert "sk-test-not-real" not in repr(Settings(_env_file=None))
