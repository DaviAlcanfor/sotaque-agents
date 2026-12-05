import json
from collections.abc import Iterator
from datetime import UTC, datetime

import httpx
import pytest
import respx

from agent_api.config import get_settings
from agent_api.db.repository import SqlLearnerRepository
from agent_api.domain.languages import Language
from agent_api.domain.levels import CefrLevel
from agent_api.domain.models import LearnerProfile, ReviewCard

HEADERS = {"X-Internal-Key": "internal-test"}
LINK_URL = "https://core.test/api/v1/internal/chat-links"


@pytest.fixture
def core(monkeypatch: pytest.MonkeyPatch) -> Iterator[respx.MockRouter]:
    monkeypatch.setattr(get_settings(), "core_api_url", "https://core.test")
    with respx.mock(assert_all_called=False) as mock:
        yield mock


async def say(client: httpx.AsyncClient, text: str) -> str:
    r = await client.post("/v1/conversations/u1/messages", json={"text": text}, headers=HEADERS)
    assert r.status_code == 200, r.text
    return str(r.json()["text"])


async def test_connect_sends_the_learner_to_the_core_api(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, core: respx.MockRouter
) -> None:
    route = core.post(LINK_URL).respond(json={"first_name": "Davi", "cards_imported": 1})
    await repo.set_active_language("u1", Language.FR)
    await repo.save_profile(
        LearnerProfile(user_id="u1", language=Language.FR, display_name="Davi", level=CefrLevel.A2)
    )
    await repo.add_cards(
        [
            ReviewCard(
                user_id="u1",
                language=Language.FR,
                front='Corrija: "je vais"',
                back="je suis allé",
                lapses=2,
                due_at=datetime(2026, 12, 6, tzinfo=UTC),
            )
        ]
    )

    reply = await say(client, "/conectar 123456")

    assert "Pronto" in reply and "1 cartão" in reply
    body = json.loads(route.calls.last.request.content)
    assert (body["code"], body["chat_user_id"], body["name"]) == ("123456", "u1", "Davi")
    assert body["learners"] == [{"language": "fr", "level": "A2"}]
    assert body["cards"][0]["back"] == "je suis allé" and body["cards"][0]["lapses"] == 2


async def test_a_new_chat_can_connect_before_choosing_a_language(
    client: httpx.AsyncClient, core: respx.MockRouter
) -> None:
    route = core.post(LINK_URL).respond(json={"first_name": "", "cards_imported": 0})

    reply = await say(client, "/conectar 123456")

    assert "Pronto" in reply
    assert json.loads(route.calls.last.request.content)["learners"] == []


async def test_a_wrong_code_gets_the_core_api_reason(
    client: httpx.AsyncClient, core: respx.MockRouter
) -> None:
    core.post(LINK_URL).respond(status_code=404)

    assert "não vale" in await say(client, "/conectar 654321")


async def test_without_a_code_explains_where_to_find_it(
    client: httpx.AsyncClient, core: respx.MockRouter
) -> None:
    route = core.post(LINK_URL)

    assert "Perfil" in await say(client, "/conectar")
    assert not route.called
