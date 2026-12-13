import pytest

from agent_api.config import Settings
from agent_api.domain.levels import Interest
from agent_api.domain.models import LearnerProfile
from agent_api.prompts.context import prompt_context


def test_pasted_variables_lose_surrounding_whitespace(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_GATEWAY_API_KEY", "vck_teste\n")
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@host/db ")
    monkeypatch.setenv("INTERNAL_API_KEY", " segredo\r\n")

    settings = Settings()

    assert settings.ai_gateway_api_key.get_secret_value() == "vck_teste"
    assert settings.internal_api_key.get_secret_value() == "segredo"


def test_the_tutor_hears_which_games_the_learner_likes() -> None:
    learner = LearnerProfile(
        user_id="app",
        language="fr",
        interests=[Interest.GAMES, Interest.MUSIC],
        interest_details={Interest.GAMES: ["Elden Ring", "Minecraft"]},
    )

    assert prompt_context(learner).interests == "games (Elden Ring, Minecraft), music"
