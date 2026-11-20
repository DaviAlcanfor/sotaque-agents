from pydantic import BaseModel, Field


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    display_name: str | None = None


class CorrectionOut(BaseModel):
    original: str
    corrected: str
    explanation_pt: str


class ReplyImage(BaseModel):
    png_b64: str
    caption: str = ""


class ReplyFile(BaseModel):
    filename: str
    mime: str
    data_b64: str
    caption: str = ""


class AgentReply(BaseModel):
    text: str
    corrections: list[CorrectionOut] = Field(default_factory=list)
    transcript: str | None = None  # preenchido quando a entrada foi áudio
    audio_ogg_b64: str | None = None  # nota de voz OGG/Opus, se o aluno ativou /voz
    images: list[ReplyImage] = Field(default_factory=list)  # lições de alfabeto e cartões
    files: list[ReplyFile] = Field(default_factory=list)  # ex.: baralho do /anki


class OutboundMessage(BaseModel):
    """Mensagem proativa (missão diária) enviada pelo agent-api ao gateway."""

    user_id: str
    reply: AgentReply


class DispatchResult(BaseModel):
    sent: int
    failed: int
