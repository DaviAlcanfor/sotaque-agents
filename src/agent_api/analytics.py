"""Eventos do BI, mandados ao core-api (`POST /api/v1/internal/events`).

Catálogo em `sotaque-database/docs/eventos.md`. O agents manda o id do canal e o core-api grava
só um HMAC dele. `properties` nunca leva texto, áudio ou telefone: tamanho sim, conteúdo não.
Evento é medida: se o core-api não responder, o aluno não percebe (só o log registra quantos).
"""

import logging
from datetime import UTC, datetime
from typing import Final, Literal

import httpx
from pydantic import BaseModel, Field

from agent_api.config import get_settings
from agent_api.domain.models import LearnerProfile

logger = logging.getLogger("agent_api.analytics")

EventType = Literal[
    "signed_up",
    "onboarding_done",
    "message_sent",
    "correction_shown",
    "card_reviewed",
    "mission_completed",
    "level_up",
]
Channel = Literal["whatsapp", "telegram"]
Properties = dict[str, str | int | float | bool]
SEND_TIMEOUT_S: Final = 5
TELEGRAM_PREFIX: Final = "tg:"  # o mesmo do telegram-gateway (`handler.user_id_of`)


class Event(BaseModel):
    user_id: str
    occurred_at: datetime
    event_type: EventType
    channel: Channel
    language: str
    level: str
    properties: Properties = Field(default_factory=dict)


def channel_of(user_id: str) -> Channel:
    return "telegram" if user_id.startswith(TELEGRAM_PREFIX) else "whatsapp"


def event(learner: LearnerProfile, event_type: EventType, **properties: str | int | bool) -> Event:
    return Event(
        user_id=learner.user_id,
        occurred_at=datetime.now(UTC),
        event_type=event_type,
        channel=channel_of(learner.user_id),
        language=learner.language.value,
        level=learner.level.value,
        properties=properties,
    )


async def send(http: httpx.AsyncClient, events: list[Event]) -> None:
    """Roda depois da resposta (BackgroundTasks). Sem `CORE_API_URL`, não manda nada."""
    settings = get_settings()
    if not events or not settings.core_api_url:
        return

    try:
        response = await http.post(
            f"{settings.core_api_url}/api/v1/internal/events",
            headers={"X-Internal-Key": settings.internal_api_key.get_secret_value()},
            json={"events": [e.model_dump(mode="json") for e in events]},
            timeout=SEND_TIMEOUT_S,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        logger.warning("analytics: %d evento(s) não entregues ao core-api", len(events))
