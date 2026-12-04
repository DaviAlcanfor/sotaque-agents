import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import httpx
import pytest
import respx
from pydantic import BaseModel

from agent_api.config import get_settings
from agent_api.db.repository import SqlLearnerRepository
from agent_api.domain.languages import Language
from agent_api.domain.levels import Interest
from agent_api.domain.models import CorrectionResult, LearnerProfile, Mistake, ReviewCard

HEADERS = {"X-Internal-Key": "internal-test"}
EVENTS_URL = "https://core.test/api/v1/internal/events"
Script = dict[type[BaseModel], BaseModel]
PASSE = Mistake(
    original="je vais", corrected="je suis allé", category="grammar", explanation_pt="Passado."
)


@pytest.fixture
def core(monkeypatch: pytest.MonkeyPatch) -> Iterator[respx.Route]:
    monkeypatch.setattr(get_settings(), "core_api_url", "https://core.test")
    with respx.mock(assert_all_called=False) as mock:
        yield mock.post(EVENTS_URL).respond(json={"accepted": 1})


def sent(route: respx.Route) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    for call in route.calls:
        events.extend(json.loads(call.request.content)["events"])
    return events


async def onboard(repo: SqlLearnerRepository, user_id: str) -> None:
    await repo.set_active_language(user_id, Language.FR)
    await repo.save_profile(
        LearnerProfile(
            user_id=user_id,
            language=Language.FR,
            display_name="Davi",
            onboarded=True,
            interests=[Interest.GAMES],
        )
    )


async def say(client: httpx.AsyncClient, user_id: str, text: str) -> httpx.Response:
    return await client.post(
        f"/v1/conversations/{user_id}/messages", json={"text": text}, headers=HEADERS
    )


async def test_a_corrected_message_sends_size_and_category_never_the_text(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script, core: respx.Route
) -> None:
    await onboard(repo, "5511999998888")
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=True, mistakes=[PASSE])

    assert (await say(client, "5511999998888", "Samedi je vais au cinéma")).status_code == 200

    events = sent(core)
    assert [e["event_type"] for e in events] == ["message_sent", "correction_shown"]
    assert events[0]["properties"] == {"kind": "text", "chars": 24}
    assert events[1]["properties"] == {"category": "grammar"}
    assert {e["channel"] for e in events} == {"whatsapp"}
    assert "cinéma" not in core.calls[0].request.content.decode()


async def test_telegram_users_are_tagged_with_their_channel(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script, core: respx.Route
) -> None:
    await onboard(repo, "tg:123456789")
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=False)

    await say(client, "tg:123456789", "Bonjour")

    assert {e["channel"] for e in sent(core)} == {"telegram"}


async def test_level_up_and_review_answers_are_events(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, core: respx.Route
) -> None:
    await onboard(repo, "u1")

    await say(client, "u1", "/nivel b1")
    await say(client, "u1", "/nivel a2")  # descer não é level_up

    due = datetime.now(UTC) - timedelta(days=1)
    await repo.add_cards(
        [ReviewCard(user_id="u1", language=Language.FR, front="f", back="je suis allé", due_at=due)]
    )
    await say(client, "u1", "/revisar")
    await say(client, "u1", "je suis allé")

    level_ups = [e for e in sent(core) if e["event_type"] == "level_up"]
    assert [e["properties"] for e in level_ups] == [{"from": "A1", "to": "B1"}]
    reviewed = [e for e in sent(core) if e["event_type"] == "card_reviewed"]
    assert [e["properties"] for e in reviewed] == [{"correct": True}]


async def test_core_api_down_never_breaks_the_reply(
    client: httpx.AsyncClient,
    repo: SqlLearnerRepository,
    llm_script: Script,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(get_settings(), "core_api_url", "https://core.test")
    await onboard(repo, "u1")
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=False)

    with respx.mock(assert_all_called=False) as mock:
        mock.post(EVENTS_URL).mock(side_effect=httpx.ConnectError("down"))
        response = await say(client, "u1", "Bonjour")

    assert response.status_code == 200


async def test_without_core_api_url_nothing_is_sent(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, llm_script: Script
) -> None:
    await onboard(repo, "u1")
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=False)

    with respx.mock(assert_all_called=False) as mock:
        route = mock.post(EVENTS_URL)
        await say(client, "u1", "Bonjour")

    assert not route.called


async def test_first_language_choice_is_signed_up_once(
    client: httpx.AsyncClient, core: respx.Route
) -> None:
    await say(client, "tg:42", "Oi")  # menu, sem idioma ainda
    await say(client, "tg:42", "francês")
    await say(client, "tg:42", "/idioma inglês")  # troca não é cadastro

    signups = [e for e in sent(core) if e["event_type"] == "signed_up"]
    assert [(e["channel"], e["language"]) for e in signups] == [("telegram", "fr")]
