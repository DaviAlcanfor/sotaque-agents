import asyncio
import logging
from collections import defaultdict
from datetime import UTC, datetime
from typing import Final

from pydantic_ai.usage import RunUsage

from agent_api.alphabet.curriculum import find_item, lesson_caption
from agent_api.alphabet.render import render_symbol
from agent_api.api.commands import handle_local_command
from agent_api.api.deps import TurnDeps
from agent_api.api.language import handle_language
from agent_api.config import get_settings
from agent_api.domain.languages import Language
from agent_api.domain.models import LearnerProfile
from agent_api.domain.pending import ChatLine
from agent_api.domain.streak import local_today, next_streak
from agent_api.prompts.correction import CORRECTION_PROMPT_VERSION
from agent_api.prompts.tutor import TUTOR_PROMPT_VERSION
from agent_api.schemas.conversation import AgentReply, CorrectionOut, ReplyImage
from agent_api.tutor.dispatch import dispatch
from agent_api.tutor.turn import HISTORY_WINDOW, Command, Outcome, Turn

logger = logging.getLogger("agent_api.turn")

COMMANDS: Final[dict[str, Command]] = {
    "/revisar": "review",
    "/missao": "mission",
    "/alfabeto": "alphabet",
    "/quiz": "quiz",
    "/simulado": "exam",
    "/sair": "cancel",
}
_TOKENS_PER_MTOK: Final = 1_000_000

# ponytail: um Lock por usuário em memória; vale para 1 instância. Com várias, mover para Postgres.
_user_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)


def _log_usage(usage: RunUsage, language: Language) -> None:
    """Loga versões de prompt e custo estimado. Sem user_id nem texto (AGENTS.md)."""
    settings = get_settings()
    cost = (
        usage.input_tokens * settings.price_in_per_mtok
        + usage.output_tokens * settings.price_out_per_mtok
    ) / _TOKENS_PER_MTOK
    logger.info(
        "turn lang=%s prompts=%s,%s tokens_in=%d tokens_out=%d est_cost_usd=%.6f",
        language.value,
        TUTOR_PROMPT_VERSION,
        CORRECTION_PROMPT_VERSION,
        usage.input_tokens,
        usage.output_tokens,
        cost,
    )


def _images(language: Language, outcome: Outcome) -> list[ReplyImage]:
    """Lição leva legenda (com a resposta); pergunta de revisão vai sem legenda."""
    images: list[ReplyImage] = []
    for symbol in outcome.lesson_symbols:
        item = find_item(language, symbol)
        caption = lesson_caption(language, item) if item else ""
        images.append(ReplyImage(png_b64=render_symbol(language, symbol), caption=caption))
    images.extend(ReplyImage(png_b64=render_symbol(language, s)) for s in outcome.quiz_symbols)
    return images


async def _build_turn(learner: LearnerProfile, text: str, deps: TurnDeps) -> Turn:
    repository = deps.repository
    head, _, arg = text.strip().partition(" ")
    return Turn(
        learner=learner,
        text=text,
        command=COMMANDS.get(head.lower(), "none"),
        command_arg=arg.strip(),
        pending=await repository.get_pending(learner.user_id, learner.language),
        history=await repository.recent_chat(learner.user_id, learner.language, HISTORY_WINDOW),
        repository=repository,
        now=datetime.now(UTC),
    )


async def _persist(turn: Turn, outcome: Outcome) -> None:
    learner, repository = turn.learner, turn.repository
    await repository.add_chat(
        learner.user_id,
        learner.language,
        [ChatLine(role="user", text=turn.text), ChatLine(role="assistant", text=outcome.reply)],
    )
    if outcome.pending != turn.pending:
        await repository.set_pending(learner.user_id, learner.language, outcome.pending)


async def _build_reply(turn: Turn, outcome: Outcome, deps: TurnDeps) -> AgentReply:
    correction = outcome.correction
    # correction só existe no caminho de conversa: é nele que vale falar e contar missão.
    if correction is not None:
        await _count_mission(deps, turn.learner, turn.now)
    audio = (
        await deps.tts.synthesize_ogg_b64(outcome.reply)
        if correction is not None and turn.learner.voice_replies
        else None
    )
    return AgentReply(
        text=outcome.reply,
        corrections=[
            CorrectionOut(
                original=m.original, corrected=m.corrected, explanation_pt=m.explanation_pt
            )
            for m in (correction.mistakes if correction else [])
        ],
        audio_ogg_b64=audio,
        images=_images(turn.learner.language, outcome),
    )


async def run_turn(user_id: str, text: str, deps: TurnDeps) -> AgentReply:
    async with _user_locks[user_id]:
        language_reply = await handle_language(user_id, text, deps.repository)
        if language_reply is not None:
            return language_reply

        local_reply = await handle_local_command(user_id, text, deps)
        if local_reply is not None:
            return local_reply

        language = await deps.repository.get_active_language(user_id)
        assert language is not None  # handle_language garante um idioma ativo daqui em diante
        learner = await deps.repository.get_or_create(user_id, language)
        turn = await _build_turn(learner, text, deps)
        outcome = await dispatch(turn)
        await _persist(turn, outcome)
        _log_usage(turn.usage, language)
        return await _build_reply(turn, outcome, deps)


async def _count_mission(deps: TurnDeps, learner: LearnerProfile, now: datetime) -> None:
    today = local_today(now)
    if not await deps.repository.complete_open_mission(learner.user_id, learner.language, today):
        return
    fresh = await deps.repository.get_or_create(learner.user_id, learner.language)
    streak = next_streak(fresh.streak_days, fresh.last_mission_date, today)
    await deps.repository.save_profile(
        fresh.model_copy(update={"streak_days": streak, "last_mission_date": today})
    )
