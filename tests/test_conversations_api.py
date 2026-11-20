from datetime import UTC, datetime, timedelta

import httpx
from pydantic import BaseModel

from agent_api.db.repository import SqlLearnerRepository
from agent_api.domain.levels import CefrLevel, Interest
from agent_api.domain.models import (
    CorrectionResult,
    LearnerProfile,
    Mission,
    Mistake,
    ReviewCard,
)
from agent_api.domain.streak import local_today
from agent_api.graph.nodes.onboarding import OnboardingStep
from agent_api.graph.nodes.review import Verdict

HEADERS = {"X-Internal-Key": "internal-test"}
Script = dict[type[BaseModel], BaseModel]

WENT = Mistake(
    original="I go",
    corrected="I went",
    category="grammar",
    explanation_pt="Passado de go é went.",
)


async def _onboarded(repo: SqlLearnerRepository, **extra: object) -> None:
    await repo.save_profile(
        LearnerProfile(
            user_id="u1",
            display_name="Davi",
            onboarded=True,
            interests=[Interest.GAMES],
            **extra,  # type: ignore[arg-type]
        )
    )


async def test_requires_internal_key(client: httpx.AsyncClient) -> None:
    assert (
        await client.post("/v1/conversations/u1/messages", json={"text": "hi"})
    ).status_code == 422
    bad = await client.post(
        "/v1/conversations/u1/messages", json={"text": "hi"}, headers={"X-Internal-Key": "x"}
    )
    assert bad.status_code == 401


async def test_correction_and_reply_and_card_saved(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await _onboarded(repo)
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=True, mistakes=[WENT])

    response = await client.post(
        "/v1/conversations/u1/messages", json={"text": "I go to school yesterday"}, headers=HEADERS
    )

    body = response.json()
    assert response.status_code == 200
    assert body["corrections"][0]["corrected"] == "I went"
    assert body["text"].startswith("Nice!")
    assert body["audio_ogg_b64"] is None
    assert (await repo.mistake_counts("u1")) == {"grammar": 1}


async def test_voice_replies_return_audio(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await _onboarded(repo, voice_replies=True)
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=False)

    body = (
        await client.post(
            "/v1/conversations/u1/messages", json={"text": "I like games"}, headers=HEADERS
        )
    ).json()

    assert body["audio_ogg_b64"] == "T0dH"


async def test_onboarding_completes_profile(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    llm_script[OnboardingStep] = OnboardingStep(
        reply_pt="Pronto!",
        display_name="Davi",
        level=CefrLevel.A2,
        interests=[Interest.GAMES],
        is_complete=True,
    )

    body = (
        await client.post(
            "/v1/conversations/u1/messages", json={"text": "Oi, sou o Davi"}, headers=HEADERS
        )
    ).json()

    assert body == {
        "text": "Pronto!",
        "corrections": [],
        "transcript": None,
        "audio_ogg_b64": None,
    }
    learner = await repo.get_or_create("u1")
    assert learner.onboarded and learner.level == CefrLevel.A2


async def test_review_flow(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await _onboarded(repo)
    past = datetime.now(UTC) - timedelta(days=1)
    await repo.add_cards(
        [ReviewCard(user_id="u1", front='Corrija: "I go"', back="I went", due_at=past)]
    )

    async def post(text: str) -> dict[str, object]:
        r = await client.post("/v1/conversations/u1/messages", json={"text": text}, headers=HEADERS)
        return dict(r.json())

    assert (await post("/revisar"))["text"] == 'Corrija: "I go"'
    # resposta fora do grafo de conversa: não gera correção nem passa pelo tutor
    answer = await post("i went!")
    assert answer["text"] == "✅ Correto!\n\nNada para revisar hoje 🎉"
    assert answer["corrections"] == []
    card = await repo.get_card(1)
    assert card is not None and card.box == 2

    assert (await post("/revisar"))["text"] == "Nada para revisar hoje 🎉"


async def test_review_wrong_answer_uses_llm_verdict(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await _onboarded(repo)
    past = datetime.now(UTC) - timedelta(days=1)
    await repo.add_cards(
        [ReviewCard(user_id="u1", front='Corrija: "I go"', back="I went", box=3, due_at=past)]
    )
    llm_script[Verdict] = Verdict(correct=False)

    await client.post("/v1/conversations/u1/messages", json={"text": "/revisar"}, headers=HEADERS)
    body = (
        await client.post("/v1/conversations/u1/messages", json={"text": "I goed"}, headers=HEADERS)
    ).json()

    assert body["text"].startswith("❌ O certo era: I went")
    card = await repo.get_card(1)
    assert card is not None and card.box == 1


async def test_mission_answer_counts_streak(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await _onboarded(repo)
    llm_script[Mission] = Mission(
        title="My game", task_en="Describe your game.", hint_pt="Use I like", target_words=["fun"]
    )
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=False)

    mission = (
        await client.post(
            "/v1/conversations/u1/messages", json={"text": "/missao"}, headers=HEADERS
        )
    ).json()
    assert "Describe your game." in mission["text"]
    assert (await repo.get_or_create("u1")).streak_days == 0

    await client.post(
        "/v1/conversations/u1/messages", json={"text": "I like Zelda"}, headers=HEADERS
    )
    learner = await repo.get_or_create("u1")
    assert learner.streak_days == 1
    assert learner.last_mission_date == local_today(datetime.now(UTC))

    await client.post("/v1/conversations/u1/messages", json={"text": "More text"}, headers=HEADERS)
    assert (await repo.get_or_create("u1")).streak_days == 1  # sem missão aberta, não soma


async def test_progress_and_preferences(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo)
    now = datetime.now(UTC)
    await repo.add_cards(
        [
            ReviewCard(user_id="u1", front="a", back="b", category="spelling", due_at=now),
            ReviewCard(user_id="u1", front="c", back="d", category="spelling", due_at=now),
            ReviewCard(user_id="u1", front="e", back="f", category="grammar", due_at=now),
        ]
    )

    progress = (await client.get("/v1/learners/u1/progress", headers=HEADERS)).json()
    assert progress["mistakes_by_category"] == {"spelling": 2, "grammar": 1}
    assert "escrita" in progress["next_goal"]

    patched = (
        await client.patch(
            "/v1/learners/u1/preferences", json={"voice_replies": True}, headers=HEADERS
        )
    ).json()
    assert patched["voice_replies"] is True
    assert (await repo.get_or_create("u1")).voice_replies is True
