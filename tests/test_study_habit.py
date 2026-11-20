import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
import respx

from agent_api.api.routes import internal
from agent_api.db.repository import SqlLearnerRepository
from agent_api.domain.languages import Language
from agent_api.domain.reminders import parse_hours, reminder_due
from conftest import HEADERS
from test_conversations_api import _card, _onboarded, _say

FR, ZH = Language.FR, Language.ZH
OUTBOUND = "https://gateway.test/outbound"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("9 13 20", [9, 13, 20]),
        ("20,9;13", [9, 13, 20]),
        ("9h 19h", [9, 19]),
        ("9 9 9", [9]),
        ("24", None),
        ("1 2 3 4 5", None),  # acima do teto de mensagens por dia
        ("abc", None),
        ("", None),
    ],
)
def test_parse_hours(text: str, expected: list[int] | None) -> None:
    assert parse_hours(text) == expected


def test_reminder_due_uses_brasilia_hour_and_sends_once_per_slot() -> None:
    noon_utc = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)  # 09:00 em São Paulo
    assert reminder_due(noon_utc, [9, 19], None)
    assert not reminder_due(noon_utc, [10, 19], None)  # 12h UTC não é 12h local
    later_same_hour = noon_utc + timedelta(minutes=10)  # 09:10: o cron atrasou ou rodou de novo
    assert not reminder_due(later_same_hour, [9], noon_utc)  # já mandou neste horário
    assert reminder_due(
        noon_utc, [9], noon_utc - timedelta(hours=1)
    )  # o último foi no horário anterior
    assert reminder_due(noon_utc, [9], noon_utc - timedelta(days=1))  # ontem não conta


async def test_reminders_command_shows_sets_and_validates(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo)

    assert "09h e 19h" in str((await _say(client, "/lembretes"))["text"])
    assert "desligados" in str((await _say(client, "/lembretes off"))["text"])
    assert (await repo.get_prefs("u1")).reminder_hours == []
    assert "08h e 13h e 21h" in str((await _say(client, "/lembretes 8 13 21"))["text"])
    assert (await repo.get_prefs("u1")).reminder_hours == [8, 13, 21]
    assert "Não entendi" in str((await _say(client, "/lembretes 99"))["text"])
    await _say(client, "/lembretes on")
    assert (await repo.get_prefs("u1")).reminder_hours == [9, 19]


@respx.mock
async def test_dispatch_starts_a_review_session_for_due_cards(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _onboarded(repo, FR)
    await repo.add_cards([_card(FR, 'Corrija: "je vais"', "je suis allé")])
    monkeypatch.setattr(internal, "reminder_due", lambda *_: True)
    outbound = respx.post(OUTBOUND).respond(json={"status": "sent"})

    result = await client.post("/internal/reminders/dispatch", headers=HEADERS)

    assert result.json() == {"sent": 1, "failed": 0}
    body = json.loads(outbound.calls.last.request.content)
    assert body["user_id"] == "u1"
    assert body["reply"]["text"].startswith("📚 Hora de estudar! Você tem 1 cartão(ões)")
    assert 'Corrija: "je vais"' in body["reply"]["text"]
    assert (await repo.get_prefs("u1")).last_reminder_at is not None

    # a resposta do aluno já é a resposta do cartão (a sessão foi aberta pelo lembrete)
    answer = await _say(client, "je suis allé")
    assert str(answer["text"]).startswith("✅ Correto!")


@respx.mock
async def test_dispatch_sends_next_alphabet_lesson_when_nothing_is_due(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _onboarded(repo, ZH)
    monkeypatch.setattr(internal, "reminder_due", lambda *_: True)
    outbound = respx.post(OUTBOUND).respond(json={"status": "sent"})

    await client.post("/internal/reminders/dispatch", headers=HEADERS)

    reply = json.loads(outbound.calls.last.request.content)["reply"]
    assert "Próxima lição do alfabeto" in reply["text"]
    assert len(reply["images"]) == 3


@respx.mock
async def test_dispatch_is_silent_when_there_is_nothing_to_study_or_not_the_hour(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _onboarded(repo, FR)  # francês, sem cartões: não há o que estudar
    outbound = respx.post(OUTBOUND).respond(json={})
    monkeypatch.setattr(internal, "reminder_due", lambda *_: True)
    assert (await client.post("/internal/reminders/dispatch", headers=HEADERS)).json()["sent"] == 0

    await repo.add_cards([_card(FR, "f", "b")])
    monkeypatch.setattr(internal, "reminder_due", lambda *_: False)  # fora do horário
    assert (await client.post("/internal/reminders/dispatch", headers=HEADERS)).json()["sent"] == 0
    assert not outbound.called


@respx.mock
async def test_dispatch_counts_gateway_failures_and_does_not_mark_reminded(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _onboarded(repo, FR)
    await repo.add_cards([_card(FR, "f", "b")])
    monkeypatch.setattr(internal, "reminder_due", lambda *_: True)
    respx.post(OUTBOUND).respond(status_code=403)  # fora da allowlist do gateway

    result = await client.post("/internal/reminders/dispatch", headers=HEADERS)

    assert result.json() == {"sent": 0, "failed": 1}
    assert (await repo.get_prefs("u1")).last_reminder_at is None  # tenta de novo na próxima hora
