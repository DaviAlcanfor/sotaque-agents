from datetime import UTC, datetime, timedelta

import httpx
import pytest
from pydantic import BaseModel

from agent_api.db.repository import SqlLearnerRepository
from agent_api.domain.languages import Language
from agent_api.domain.levels import CefrLevel, Interest
from agent_api.domain.models import (
    CorrectionResult,
    LearnerProfile,
    Mission,
    Mistake,
    ReviewCard,
)
from agent_api.domain.streak import local_today
from agent_api.llm.outputs import OnboardingStep, Verdict

HEADERS = {"X-Internal-Key": "internal-test"}
Script = dict[type[BaseModel], BaseModel]
FR, ZH = Language.FR, Language.ZH

PASSE = Mistake(
    original="je vais",
    corrected="je suis allé",
    category="grammar",
    explanation_pt="Passado pede passé composé.",
)


async def _onboarded(
    repo: SqlLearnerRepository, language: Language = FR, name: str = "Davi"
) -> None:
    await repo.set_active_language("u1", language)
    await repo.save_profile(
        LearnerProfile(
            user_id="u1",
            language=language,
            display_name=name,
            onboarded=True,
            interests=[Interest.GAMES],
        )
    )


def _card(language: Language, front: str, back: str, **extra: object) -> ReviewCard:
    due = datetime.now(UTC) - timedelta(days=1)
    return ReviewCard(
        user_id="u1",
        language=language,
        front=front,
        back=back,
        due_at=due,
        **extra,  # type: ignore[arg-type]
    )


async def _say(client: httpx.AsyncClient, text: str) -> dict[str, object]:
    r = await client.post("/v1/conversations/u1/messages", json={"text": text}, headers=HEADERS)
    assert r.status_code == 200, r.text
    return dict(r.json())


async def test_requires_internal_key(client: httpx.AsyncClient) -> None:
    body = {"text": "hi"}
    assert (await client.post("/v1/conversations/u1/messages", json=body)).status_code == 422
    bad = await client.post(
        "/v1/conversations/u1/messages", json=body, headers={"X-Internal-Key": "x"}
    )
    assert bad.status_code == 401


async def test_first_contact_asks_for_language_then_onboards(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    menu = await _say(client, "Oi!")
    assert "Qual idioma" in str(menu["text"]) and "Francês" in str(menu["text"])
    assert await repo.get_active_language("u1") is None

    chosen = await _say(client, "francês")
    assert "como posso te chamar" in str(chosen["text"])
    assert await repo.get_active_language("u1") == FR

    llm_script[OnboardingStep] = OnboardingStep(
        reply_pt="Pronto!",
        display_name="Davi",
        level=CefrLevel.A2,
        interests=[Interest.MUSIC],
        is_complete=True,
    )
    done = await _say(client, "Davi, já estudei um pouco")
    assert done["text"] == "Pronto!"
    learner = await repo.get_or_create("u1", FR)
    assert learner.onboarded and learner.level == CefrLevel.A2


async def test_language_command_menu_and_switch_keeps_name(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, FR)

    menu = str((await _say(client, "/idioma"))["text"])
    assert "Chinês" in menu and "Árabe" in menu and "Atual: 🇫🇷 Francês" in menu

    switched = str((await _say(client, "/idioma zh"))["text"])
    assert "Chinês" in switched
    assert await repo.get_active_language("u1") == ZH
    zh = await repo.get_or_create("u1", ZH)
    assert zh.display_name == "Davi" and not zh.onboarded  # nome herdado, onboarding pendente

    await _say(client, "/idioma fr")  # volta; o perfil francês continua intacto
    assert (await repo.get_or_create("u1", FR)).onboarded


async def test_correction_uses_active_language_and_saves_card(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await _onboarded(repo, FR)
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=True, mistakes=[PASSE])

    body = await _say(client, "Hier, je vais à l'école")

    corrections = body["corrections"]
    assert isinstance(corrections, list) and corrections[0]["corrected"] == "je suis allé"
    assert str(body["text"]).startswith("Nice!")
    assert body["audio_ogg_b64"] is None
    assert await repo.mistake_counts("u1", FR) == {"grammar": 1}
    assert await repo.mistake_counts("u1", ZH) == {}  # outro idioma não é afetado


async def test_voice_replies_return_audio(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await _onboarded(repo)
    await repo.set_voice_replies("u1", True)
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=False)

    assert (await _say(client, "J'aime les jeux"))["audio_ogg_b64"] == "T0dH"


async def test_review_only_serves_cards_of_active_language(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, FR)
    await repo.add_cards(
        [
            _card(ZH, "zh-card", "三本书"),
            _card(FR, 'Corrija: "je vais"', "je suis allé"),
        ]
    )

    assert (await _say(client, "/revisar"))["text"] == 'Corrija: "je vais"'
    answer = await _say(client, "Je suis allé!")
    assert answer["text"] == "✅ Correto!\n\nNada para revisar hoje 🎉"
    assert answer["corrections"] == []
    card = await repo.get_card(2)
    assert card is not None and card.box == 2


async def test_review_wrong_answer_uses_llm_verdict(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await _onboarded(repo)
    await repo.add_cards([_card(FR, "f", "je suis allé", box=3)])
    llm_script[Verdict] = Verdict(correct=False)

    await _say(client, "/revisar")
    body = await _say(client, "je suis alé")

    assert str(body["text"]).startswith("❌ O certo era: je suis allé")
    card = await repo.get_card(1)
    assert card is not None and card.box == 1


async def test_mission_answer_counts_streak_per_language(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await _onboarded(repo)
    llm_script[Mission] = Mission(
        title="Meu jogo", task="Décris ton jeu.", hint_pt="Use j'aime", target_words=["jeu"]
    )
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=False)

    mission = await _say(client, "/missao")
    assert "Décris ton jeu." in str(mission["text"])
    assert (await repo.get_or_create("u1", FR)).streak_days == 0

    await _say(client, "J'aime Zelda")
    learner = await repo.get_or_create("u1", FR)
    assert learner.streak_days == 1
    assert learner.last_mission_date == local_today(datetime.now(UTC))

    await _say(client, "Encore du texte")
    assert (await repo.get_or_create("u1", FR)).streak_days == 1  # sem missão aberta, não soma


async def test_progress_and_preferences(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    empty = (await client.get("/v1/learners/u1/progress", headers=HEADERS)).json()
    assert empty["next_goal"] == "escolher um idioma com /idioma"

    await _onboarded(repo, FR)
    await repo.add_cards(
        [
            _card(FR, "a", "b", category="spelling"),
            _card(FR, "c", "d", category="spelling"),
            _card(FR, "e", "f", category="grammar"),
            _card(ZH, "g", "h", category="grammar"),
        ]
    )

    progress = (await client.get("/v1/learners/u1/progress", headers=HEADERS)).json()
    assert progress["language_label"] == "🇫🇷 Francês"
    assert progress["mistakes_by_category"] == {"spelling": 2, "grammar": 1}  # só o francês
    assert "escrita" in progress["next_goal"]

    patched = await client.patch(
        "/v1/learners/u1/preferences", json={"voice_replies": True}, headers=HEADERS
    )
    assert patched.json() == {"voice_replies": True}
    assert (await repo.get_or_create("u1", FR)).voice_replies is True


class _CountingStt:
    def __init__(self) -> None:
        self.calls = 0

    async def transcribe(self, audio: bytes, filename: str, language: Language) -> str:
        self.calls += 1
        return "Bonjour"


async def test_oversized_audio_is_refused_before_transcription(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, monkeypatch: pytest.MonkeyPatch
) -> None:
    from agent_api.api import deps
    from agent_api.api.routes import conversations
    from agent_api.main import app

    await _onboarded(repo)
    stt = _CountingStt()
    app.dependency_overrides[deps.get_stt] = lambda: stt
    monkeypatch.setattr(conversations, "MAX_AUDIO_BYTES", 10)

    response = await client.post(
        "/v1/conversations/u1/audio", headers=HEADERS, files={"file": ("a.ogg", b"x" * 50)}
    )

    assert response.status_code == 413
    assert stt.calls == 0
