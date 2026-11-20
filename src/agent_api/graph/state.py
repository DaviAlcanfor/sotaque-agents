from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal, NotRequired, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from agent_api.db.repository import LearnerRepository
from agent_api.domain.models import CorrectionResult, LearnerProfile

Command = Literal["review", "mission", "alphabet", "none"]


class TutorState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    learner: LearnerProfile
    command: NotRequired[Command]
    correction: NotRequired[CorrectionResult | None]
    pending_card_id: NotRequired[int | None]
    reply: NotRequired[str]
    # Só os símbolos vão no estado (o checkpoint não guarda PNGs); run_turn monta as imagens.
    lesson_symbols: NotRequired[list[str]]  # com legenda (lição)
    quiz_symbols: NotRequired[list[str]]  # sem legenda (pergunta de revisão)


@dataclass(frozen=True, slots=True)
class TutorContext:
    """Dependências por execução (não persistidas no checkpoint)."""

    repository: LearnerRepository
    now: datetime
