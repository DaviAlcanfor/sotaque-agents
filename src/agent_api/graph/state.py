from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Final, Literal, NotRequired, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from agent_api.db.repository import LearnerRepository
from agent_api.domain.models import CorrectionResult, LearnerProfile

Command = Literal["review", "mission", "alphabet", "quiz", "exam", "cancel", "none"]


class QuizState(TypedDict):
    """Sessão de quiz em andamento (pequena: vai no checkpoint)."""

    card_id: int
    correct: str  # letra certa, A-D
    answer: str  # texto certo, para o feedback
    left: int  # perguntas restantes, contando esta
    score: int


class ExamPending(TypedDict):
    section: str
    task: str  # enunciado mostrado ao aluno, para o corretor ter o contexto


# Só um modo de prática por vez: todo comando limpa os outros pendentes.
CLEAR_PENDING: Final[dict[str, None]] = {
    "pending_card_id": None,
    "pending_quiz": None,
    "pending_exam": None,
}


class TutorState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    learner: LearnerProfile
    command: NotRequired[Command]
    command_arg: NotRequired[str]
    correction: NotRequired[CorrectionResult | None]
    pending_card_id: NotRequired[int | None]
    pending_quiz: NotRequired[QuizState | None]
    pending_exam: NotRequired[ExamPending | None]
    reply: NotRequired[str]
    # Só os símbolos vão no estado (o checkpoint não guarda PNGs); run_turn monta as imagens.
    lesson_symbols: NotRequired[list[str]]  # com legenda (lição)
    quiz_symbols: NotRequired[list[str]]  # sem legenda (pergunta de revisão)


@dataclass(frozen=True, slots=True)
class TutorContext:
    """Dependências por execução (não persistidas no checkpoint)."""

    repository: LearnerRepository
    now: datetime
