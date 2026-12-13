import pytest

from agent_api.config import Settings


def test_pasted_variables_lose_surrounding_whitespace(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_GATEWAY_API_KEY", "vck_teste\n")
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@host/db ")
    monkeypatch.setenv("INTERNAL_API_KEY", " segredo\r\n")

    settings = Settings()

    assert settings.ai_gateway_api_key.get_secret_value() == "vck_teste"
    assert settings.internal_api_key.get_secret_value() == "segredo"
