import asyncio
import logging
from collections import defaultdict
from datetime import UTC, datetime
from typing import Final

from langchain_core.callbacks import UsageMetadataCallbackHandler
from langchain_core.messages import HumanMessage

from agent_api.alphabet.curriculum import find_item, lesson_caption
from agent_api.alphabet.render import render_symbol
from agent_api.api.commands import handle_local_command
from agent_api.api.deps import TurnDeps
from agent_api.api.language import handle_language
from agent_api.config import get_settings
from agent_api.domain.languages import Language
from agent_api.domain.models import LearnerProfile
from agent_api.domain.streak import local_today, next_streak
from agent_api.graph.state import Command, TutorContext
from agent_api.prompts.correction import CORRECTION_PROMPT_VERSION
from agent_api.prompts.tutor import TUTOR_PROMPT_VERSION
from agent_api.schemas.conversation import AgentReply, CorrectionOut, ReplyImage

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


def _log_usage(usage: UsageMetadataCallbackHandler, language: Language) -> None:
    """Loga versões de prompt e custo estimado. Sem user_id nem texto (AGENTS.md)."""
    settings = get_settings()
    tokens_in = sum(u["input_tokens"] for u in usage.usage_metadata.values())
    tokens_out = sum(u["output_tokens"] for u in usage.usage_metadata.values())
    cost = (
        tokens_in * settings.price_in_per_mtok + tokens_out * settings.price_out_per_mtok
    ) / _TOKENS_PER_MTOK
    logger.info(
        "turn lang=%s prompts=%s,%s tokens_in=%d tokens_out=%d est_cost_usd=%.6f",
        language.value,
        TUTOR_PROMPT_VERSION,
        CORRECTION_PROMPT_VERSION,
        tokens_in,
        tokens_out,
        cost,
    )


def _images(language: Language, lesson: list[str], quiz: list[str]) -> list[ReplyImage]:
    """Lição leva legenda (com a resposta); pergunta de revisão vai sem legenda."""
    images: list[ReplyImage] = []
    for symbol in lesson:
        item = find_item(language, symbol)
        caption = lesson_caption(language, item) if item else ""
        images.append(ReplyImage(png_b64=render_symbol(language, symbol), caption=caption))
    images.extend(ReplyImage(png_b64=render_symbol(language, s)) for s in quiz)
    return images


def thread_id(user_id: str, language: Language) -> str:
    """Uma conversa (memória) por idioma: trocar de idioma não mistura o histórico."""
    return f"{user_id}:{language.value}"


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
        now = datetime.now(UTC)
        head, _, command_arg = text.strip().partition(" ")
        command = COMMANDS.get(head.lower(), "none")
        usage = UsageMetadataCallbackHandler()
        result = await deps.graph.ainvoke(
            {
                "messages": [HumanMessage(text)],
                "learner": learner,
                "command": command,
                "command_arg": command_arg.strip(),
                "correction": None,  # evita reaproveitar a correção do checkpoint anterior
                "lesson_symbols": [],
                "quiz_symbols": [],
            },
            config={
                "configurable": {"thread_id": thread_id(user_id, language)},
                "callbacks": [usage],
            },
            context=TutorContext(repository=deps.repository, now=now),
        )
        _log_usage(usage, language)

        correction = result.get("correction")
        reply_text: str = result["reply"]
        # correction só existe no caminho de conversa: é nele que vale falar e contar missão.
        if correction is not None:
            await _count_mission(deps, learner, now)
        audio = (
            await deps.tts.synthesize_ogg_b64(reply_text)
            if correction is not None and learner.voice_replies
            else None
        )
        return AgentReply(
            text=reply_text,
            corrections=[
                CorrectionOut(
                    original=m.original, corrected=m.corrected, explanation_pt=m.explanation_pt
                )
                for m in (correction.mistakes if correction else [])
            ],
            audio_ogg_b64=audio,
            images=_images(
                language, result.get("lesson_symbols", []), result.get("quiz_symbols", [])
            ),
        )


async def _count_mission(deps: TurnDeps, learner: LearnerProfile, now: datetime) -> None:
    today = local_today(now)
    if not await deps.repository.complete_open_mission(learner.user_id, learner.language, today):
        return
    fresh = await deps.repository.get_or_create(learner.user_id, learner.language)
    streak = next_streak(fresh.streak_days, fresh.last_mission_date, today)
    await deps.repository.save_profile(
        fresh.model_copy(update={"streak_days": streak, "last_mission_date": today})
    )
