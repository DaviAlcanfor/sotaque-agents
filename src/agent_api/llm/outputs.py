"""Saídas estruturadas dos agentes (o Pydantic AI valida a resposta do modelo contra elas)."""

from pydantic import BaseModel, Field

from agent_api.domain.levels import CefrLevel, Interest


class OnboardingStep(BaseModel):
    reply_pt: str = Field(description="Próxima mensagem para o aluno, em português")
    display_name: str | None = None
    level: CefrLevel | None = None
    interests: list[Interest] = Field(default_factory=list)
    is_complete: bool


class Verdict(BaseModel):
    correct: bool


class Mnemonic(BaseModel):
    tip_pt: str = Field(description="Macete em português, no máximo 2 frases curtas")


class ExamTask(BaseModel):
    instructions_pt: str
    material: str = Field(description="Enunciado, texto ou pergunta, no idioma estudado")
    questions: list[str] = Field(default_factory=list)


class ExamFeedback(BaseModel):
    task_fulfilment: int = Field(ge=0, le=5)
    coherence: int = Field(ge=0, le=5)
    vocabulary: int = Field(ge=0, le=5)
    grammar: int = Field(ge=0, le=5)
    strengths_pt: list[str] = Field(default_factory=list, max_length=3)
    improvements_pt: list[str] = Field(default_factory=list, max_length=3)
    improved_version: str


class Translation(BaseModel):
    text_pt: str = Field(description="A fala traduzida para o português do Brasil")
