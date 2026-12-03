"""Contrato do turno sem estado, usado pelo core-api (app). O agent-api não grava nada aqui."""

from typing import Literal

from pydantic import BaseModel, Field

from agent_api.domain.languages import Language
from agent_api.domain.levels import CefrLevel
from agent_api.domain.models import Mistake

HISTORY_LIMIT = 20  # o mesmo teto de HISTORY_WINDOW do chat


class HistoryLine(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=2000)


class TurnContext(BaseModel):
    """Tudo que o turno precisa, já autorizado pelo core-api."""

    language: Language
    level: CefrLevel = CefrLevel.A1
    learner_name: str = Field(default="", max_length=80)
    history: list[HistoryLine] = Field(default_factory=list, max_length=HISTORY_LIMIT)
    text: str = Field(min_length=1, max_length=2000)


class TurnProposal(BaseModel):
    reply: str
    corrections: list[Mistake] = Field(default_factory=list)
    natural_version: str | None = None
