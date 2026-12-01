import logging
from datetime import UTC, datetime

import httpx
from fastapi import APIRouter, Depends

from agent_api.alphabet.curriculum import curriculum, has_alphabet_track
from agent_api.api.deps import HttpDep, RepositoryDep, TurnDepsDep, require_internal_key
from agent_api.api.turn import run_turn
from agent_api.config import get_settings
from agent_api.db.repository import LearnerRepository
from agent_api.domain.reminders import reminder_due
from agent_api.schemas.conversation import AgentReply, DispatchResult, OutboundMessage

logger = logging.getLogger("agent_api.dispatch")
OUTBOUND_TIMEOUT_S = 30

router = APIRouter(tags=["internal"], dependencies=[Depends(require_internal_key)])


async def _send(http: httpx.AsyncClient, user_id: str, reply: AgentReply) -> None:
    """Entrega pelo gateway, que aplica a allowlist."""
    settings = get_settings()
    response = await http.post(
        f"{settings.gateway_url}/outbound",
        headers={"X-Internal-Key": settings.internal_api_key.get_secret_value()},
        json=OutboundMessage(user_id=user_id, reply=reply).model_dump(),
        timeout=OUTBOUND_TIMEOUT_S,
    )
    response.raise_for_status()


@router.post("/missions/dispatch")
async def dispatch_missions(
    deps: TurnDepsDep, repository: RepositoryDep, http: HttpDep
) -> DispatchResult:
    """Chamado pelo cron diário."""
    sent = failed = 0
    for user_id in await repository.list_ready_user_ids():
        try:
            await _send(http, user_id, await run_turn(user_id, "/missao", deps))
            sent += 1
        except (httpx.HTTPError, ValueError):
            logger.exception("mission dispatch failed")  # sem user_id no log
            failed += 1

    return DispatchResult(sent=sent, failed=failed)


async def _study_command(
    repository: LearnerRepository, user_id: str, now: datetime
) -> tuple[str, str] | None:
    """O que estudar agora: cartões vencidos primeiro; senão a próxima lição do alfabeto."""
    language = await repository.get_active_language(user_id)
    if language is None:
        return None

    due = await repository.count_due_cards(user_id, language, now)
    if due:
        return "/revisar", f"📚 Hora de estudar! Você tem {due} cartão(ões) para revisar:\n\n"

    learner = await repository.get_or_create(user_id, language)
    if has_alphabet_track(language) and learner.alphabet_learned < len(curriculum(language)):
        return "/alfabeto", "📚 Hora de estudar! Próxima lição do alfabeto:\n\n"

    return None  # nada a fazer: melhor não mandar mensagem


@router.post("/reminders/dispatch")
async def dispatch_reminders(
    deps: TurnDepsDep, repository: RepositoryDep, http: HttpDep
) -> DispatchResult:
    """Chamado pelo cron de hora em hora. O servidor decide quem está no horário (e já manda a
    primeira pergunta: a resposta do aluno é a resposta do cartão)."""
    now = datetime.now(UTC)
    sent = failed = 0
    for user_id in await repository.list_ready_user_ids():
        prefs = await repository.get_prefs(user_id)
        if not reminder_due(now, prefs.reminder_hours, prefs.last_reminder_at):
            continue

        try:
            study = await _study_command(repository, user_id, now)
            if study is None:
                continue

            command, intro = study
            reply = await run_turn(user_id, command, deps)
            await _send(http, user_id, reply.model_copy(update={"text": intro + reply.text}))
            await repository.set_last_reminder(user_id, now)
            sent += 1
        except (httpx.HTTPError, ValueError):
            logger.exception("reminder dispatch failed")
            failed += 1

    return DispatchResult(sent=sent, failed=failed)
