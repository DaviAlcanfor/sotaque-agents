"""Contrato do turno sem estado, usado pelo core-api (app). O agent-api não grava nada aqui."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

from agent_api.audio.stt import MAX_AUDIO_BYTES
from agent_api.domain.languages import Language
from agent_api.domain.levels import CefrLevel, Interest
from agent_api.domain.models import Mistake

HISTORY_LIMIT = 20  # o mesmo teto de HISTORY_WINDOW do chat
CALL_LINES_LIMIT = 200  # o teto de falas por chamada do core-api
# 10 MB de áudio em base64 (4 caracteres a cada 3 bytes).
MAX_AUDIO_B64 = (MAX_AUDIO_BYTES + 2) // 3 * 4


# O que o aluno gosta dentro de cada interesse ("games": ["Elden Ring"]), em texto livre e curto.
InterestDetails = dict[
    Interest,
    Annotated[list[Annotated[str, Field(max_length=40)]], Field(max_length=10)],
]


class HistoryLine(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=2000)


class TurnContext(BaseModel):
    """Tudo que o turno precisa, já autorizado pelo core-api."""

    language: Language
    level: CefrLevel = CefrLevel.A1
    learner_name: str = Field(default="", max_length=80)
    interests: list[Interest] = Field(default_factory=list, max_length=len(Interest))
    interest_details: InterestDetails = Field(default_factory=dict)
    history: list[HistoryLine] = Field(default_factory=list, max_length=HISTORY_LIMIT)
    text: str = Field(min_length=1, max_length=2000)


class TurnProposal(BaseModel):
    reply: str
    corrections: list[Mistake] = Field(default_factory=list)
    natural_version: str | None = None


class CallCorrectionIn(BaseModel):
    """O que o aluno falou numa chamada ao vivo, já gravado pelo core-api."""

    language: Language
    level: CefrLevel = CefrLevel.A1
    learner_name: str = Field(default="", max_length=80)
    interests: list[Interest] = Field(default_factory=list, max_length=len(Interest))
    interest_details: InterestDetails = Field(default_factory=dict)
    lines: list[str] = Field(min_length=1, max_length=CALL_LINES_LIMIT)


class CallCorrectionOut(BaseModel):
    corrections: list[Mistake] = Field(default_factory=list)


class TranscriptionIn(BaseModel):
    """Áudio do app, repassado pelo core-api (JSON com base64: sem multipart entre serviços)."""

    language: Language
    filename: str = Field(default="audio.m4a", max_length=100)
    audio_b64: str = Field(min_length=1, max_length=MAX_AUDIO_B64)


class TranscriptionOut(BaseModel):
    transcript: str


class LiveContext(BaseModel):
    """Pedido de chamada ao vivo, já autorizado pelo core-api."""

    language: Language
    level: CefrLevel = CefrLevel.A1
    learner_name: str = Field(default="", max_length=80)
    interests: list[Interest] = Field(default_factory=list, max_length=len(Interest))
    interest_details: InterestDetails = Field(default_factory=dict)
    # Pseudônimo do aluno (nunca e-mail ou telefone), repassado à OpenAI contra abuso.
    safety_id: str = Field(min_length=1, max_length=64)


class MissionIn(BaseModel):
    """Pedido da missão do dia, já autorizado pelo core-api (que guarda uma por dia)."""

    language: Language
    level: CefrLevel = CefrLevel.A1
    learner_name: str = Field(default="", max_length=80)
    interests: list[Interest] = Field(default_factory=list, max_length=len(Interest))
    interest_details: InterestDetails = Field(default_factory=dict)


class MnemonicIn(BaseModel):
    """Cartão que o aluno errou de novo (a cada 3 erros), já autorizado pelo core-api."""

    language: Language
    level: CefrLevel = CefrLevel.A1
    card_front: str = Field(min_length=1, max_length=200)
    card_back: str = Field(min_length=1, max_length=200)


class TranslationIn(BaseModel):
    """Uma fala do tutor (legenda do modo ao vivo) para traduzir, a pedido do aluno."""

    language: Language
    text: str = Field(min_length=1, max_length=2000)


class LiveSession(BaseModel):
    """Chave efêmera do OpenAI Realtime: o app abre o WebSocket em `url` com ela."""

    client_secret: str
    expires_at: int
    url: str
