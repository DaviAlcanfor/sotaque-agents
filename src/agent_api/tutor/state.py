from dataclasses import dataclass, field
from datetime import datetime
from typing import Final, Literal

from pydantic_ai.usage import RunUsage
from pydantic_graph import BaseNode, GraphRunContext

from agent_api.analytics import Event
from agent_api.db.repository import LearnerRepository
from agent_api.domain.models import CorrectionResult, LearnerProfile
from agent_api.domain.pending import ChatLine, Pending
from agent_api.prompts.context import PromptContext, prompt_context

Command = Literal[
    "review",
    "mission",
    "alphabet",
    "quiz",
    "exam",
    "cancel",
    "none",
]

HISTORY_WINDOW: Final = 20  # últimas falas enviadas ao modelo (controle de custo)


@dataclass
class TutorState:
    """O que o grafo lê numa rodada. `usage` acumula os tokens de todos os agentes chamados."""

    learner: LearnerProfile
    text: str
    command: Command
    command_arg: str
    pending: Pending
    history: list[ChatLine]
    usage: RunUsage = field(default_factory=RunUsage)

    def context(self) -> PromptContext:
        return prompt_context(self.learner)


@dataclass(frozen=True, slots=True)
class TutorDeps:
    """Dependências da rodada (não fazem parte do estado)."""

    repository: LearnerRepository
    now: datetime
    events: list[Event] = field(default_factory=list)  # eventos do BI desta rodada


@dataclass(frozen=True, slots=True)
class Outcome:
    """Resultado da rodada. `pending` vazio (padrão) = nenhum modo de prática ativo."""

    reply: str
    pending: Pending = field(default_factory=Pending)
    correction: CorrectionResult | None = None

    # Só os símbolos: run_turn monta as imagens.
    lesson_symbols: list[str] = field(default_factory=list)  # com legenda (lição)
    quiz_symbols: list[str] = field(default_factory=list)  # sem legenda (pergunta de revisão)


TutorNode = BaseNode[TutorState, TutorDeps, Outcome]
TutorContext = GraphRunContext[TutorState, TutorDeps]
