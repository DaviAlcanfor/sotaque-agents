"""Comandos resolvidos sem o tutor (sem grafo): preferências, consultas e exportação."""

import base64
import logging
import re
from typing import Final

import httpx
from pydantic_ai.exceptions import AgentRunError

from agent_api.analytics import event
from agent_api.api.deps import TurnDeps
from agent_api.domain.exams import EXAMS, below_recommended, exams_for
from agent_api.domain.languages import LANGUAGES, Language
from agent_api.domain.levels import CefrLevel
from agent_api.domain.models import LearnerProfile
from agent_api.domain.reminders import DEFAULT_REMINDER_HOURS, MAX_REMINDER_HOURS, parse_hours
from agent_api.export.anki import build_apkg
from agent_api.schemas.conversation import AgentReply, ReplyFile

logger = logging.getLogger("agent_api.commands")

# /voz e /progresso são do gateway; qualquer "/algo" que não esteja aqui ganha a ajuda.
TUTOR_COMMANDS: Final = {"/revisar", "/missao", "/alfabeto", "/quiz", "/simulado", "/sair"}
LOCAL_COMMANDS: Final = {"/nivel", "/lembretes", "/prova", "/criadores", "/anki"}

APKG_MIME: Final = "application/octet-stream"
MAX_ANSWER_CHARS: Final = 1800
_CITATION_MARK: Final = re.compile(r"\s*\[\d+\]")  # marcadores [1][3] não levam a lugar nenhum

HELP: Final = (
    "📚 *Comandos*\n"
    "/idioma · trocar de idioma\n"
    "/revisar · cartões do dia (repetição espaçada)\n"
    "/quiz · 5 perguntas de múltipla escolha\n"
    "/alfabeto · símbolos com imagens (chinês e árabe)\n"
    "/missao · missão do dia\n"
    "/progresso · seu progresso\n"
    "/nivel · ver ou mudar o nível (A1 a B2)\n"
    "/lembretes · horários das mensagens de estudo\n"
    "/prova · escolher prova (TOEFL, DELF...) e /simulado para treinar\n"
    "/criadores · achar YouTubers e streamers no idioma\n"
    "/anki · exportar seus cartões para o Anki\n"
    "/voz on|off · respostas em áudio\n"
    "/conectar · ligar ao app (o código está no Perfil do app)\n"
    "/sair · parar uma prática em andamento"
)


async def handle_local_command(user_id: str, text: str, deps: TurnDeps) -> AgentReply | None:
    """Comandos resolvidos sem o tutor. None = segue para o tutor (ou já foi tratado antes)."""
    stripped = text.strip()
    if not stripped.startswith("/"):
        return None

    head, _, arg = stripped.partition(" ")
    head, arg = head.lower(), arg.strip()

    if head in TUTOR_COMMANDS | {"/idioma"}:  # /idioma é tratado em api/language.py
        return None

    if head == "/lembretes":
        return await _reminders(user_id, arg, deps)

    if head not in LOCAL_COMMANDS:  # /ajuda e qualquer "/algo" desconhecido
        return _text(HELP)

    language = await deps.repository.get_active_language(user_id)
    assert language is not None  # run_turn só chega aqui com idioma ativo
    learner = await deps.repository.get_or_create(user_id, language)

    match head:
        case "/nivel":
            return await _level(learner, arg, deps)
        case "/prova":
            return await _exam(learner, arg, deps)
        case "/criadores":
            return await _creators(learner, arg, deps)
        case _:
            return await _anki(user_id, language, deps)


def _text(text: str) -> AgentReply:
    return AgentReply(text=text)


# ---------- /nivel ----------


async def _level(learner: LearnerProfile, arg: str, deps: TurnDeps) -> AgentReply:
    options = ", ".join(level.value for level in CefrLevel)

    if not arg:
        return _text(f"Nível atual: *{learner.level.value}*. Para mudar: /nivel {options.lower()}")

    try:
        level = CefrLevel(arg.upper())
    except ValueError:
        return _text(f"Nível inválido. Use um destes: {options}.")

    await deps.repository.save_profile(learner.model_copy(update={"level": level}))
    if list(CefrLevel).index(level) > list(CefrLevel).index(learner.level):
        moved = learner.model_copy(update={"level": level})
        deps.events.append(
            event(moved, "level_up", **{"from": learner.level.value, "to": level.value})
        )

    return _text(
        f"Pronto! Nível ajustado para *{level.value}*. As próximas conversas já vêm nesse nível."
    )


# ---------- /lembretes ----------


def _hours_label(hours: list[int]) -> str:
    return " e ".join(f"{h:02d}h" for h in hours) if hours else "desligados"


async def _reminders(user_id: str, arg: str, deps: TurnDeps) -> AgentReply:
    usage = (
        "Para mudar: /lembretes on, /lembretes off ou /lembretes 9 13 20 "
        f"(até {MAX_REMINDER_HOURS} horários, horário de Brasília)."
    )

    if not arg:
        prefs = await deps.repository.get_prefs(user_id)

        return _text(f"⏰ Lembretes de estudo: {_hours_label(prefs.reminder_hours)}.\n{usage}")

    match arg.lower():
        case "on" | "ligar":
            hours = list(DEFAULT_REMINDER_HOURS)
        case "off" | "desligar":
            hours = []
        case _:
            parsed = parse_hours(arg)
            if parsed is None:
                return _text(f"Não entendi os horários. {usage}")

            hours = parsed

    await deps.repository.set_reminder_hours(user_id, hours)

    return _text(f"⏰ Lembretes de estudo: {_hours_label(hours)}.")


# ---------- /prova ----------


async def _exam(learner: LearnerProfile, arg: str, deps: TurnDeps) -> AgentReply:
    language = LANGUAGES[learner.language]

    if not arg:
        available = exams_for(learner.language)
        if not available:
            return _text(f"Ainda não há prova de referência para {language.label}.")

        options = "\n".join(f"• {e.name} → /prova {e.code}" for e in available)
        current = EXAMS[learner.exam].name if learner.exam else "nenhuma"

        return _text(f"Provas para {language.label} (atual: {current}):\n{options}")

    if arg.lower() in ("off", "nenhuma"):
        await deps.repository.save_profile(learner.model_copy(update={"exam": None}))

        return _text("Prova removida. Seguimos com a conversa normal.")

    exam = EXAMS.get(arg.lower())
    if exam is None or exam.language is not learner.language:
        return _text("Não conheço essa prova para este idioma. Use /prova para ver as opções.")

    await deps.repository.save_profile(learner.model_copy(update={"exam": exam.code}))

    warning = (
        f"\n⚠️ O {exam.name} costuma pedir nível {exam.min_level.value} ou mais; você está em "
        f"{learner.level.value}. O treino vai no seu nível, mas a prova real é mais difícil."
        if below_recommended(learner.level, exam)
        else ""
    )

    return _text(
        f"🎯 Meta: *{exam.name}*.{warning}\n"
        "Treine com /simulado escrita, fala, leitura ou vocabulario. "
        "É prática no estilo da prova, com nota estimada (não oficial)."
    )


# ---------- /criadores ----------


async def _creators(learner: LearnerProfile, arg: str, deps: TurnDeps) -> AgentReply:
    try:
        answer = await deps.search.ask(learner, arg)
    except (httpx.HTTPError, AgentRunError):
        logger.exception("creator search failed")

        return _text("A busca falhou agora 😕 Tente de novo em instantes.")

    if not answer.sources:  # sem fonte não dá para confiar em nomes: não mostra
        return _text(
            "Não consegui confirmar criadores com fontes. Tente descrever o tema de outro jeito."
        )

    text = _CITATION_MARK.sub("", answer.text).strip()[:MAX_ANSWER_CHARS]
    extra = [url for url in answer.sources if url not in text]  # as demais já estão no texto
    more = "\n\n🔗 Mais fontes:\n" + "\n".join(f"• {url}" for url in extra) if extra else ""

    return _text(
        f"🎬 *Para acompanhar em {LANGUAGES[learner.language].name_pt}*\n\n{text}{more}\n\n"
        "⚠️ Confira os canais nos links: a busca pode errar ou estar desatualizada."
    )


# ---------- /anki ----------


async def _anki(user_id: str, language: Language, deps: TurnDeps) -> AgentReply:
    cards = await deps.repository.list_cards(user_id, language)
    if not cards:
        return _text(
            "Você ainda não tem cartões. Converse (os erros viram cartões) ou use /alfabeto."
        )

    spec = LANGUAGES[language]
    data = build_apkg(language.value, spec.label, cards)
    file = ReplyFile(
        filename=f"sotaque-{language.value}.apkg",
        mime=APKG_MIME,
        data_b64=base64.b64encode(data).decode(),
        caption=f"{len(cards)} cartões de {spec.label}. Abra no AnkiDroid para importar.",
    )

    return AgentReply(text="📦 Baralho exportado! Abra o arquivo no AnkiDroid.", files=[file])
