from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from agent_api.domain.languages import Language
from agent_api.domain.levels import CefrLevel, Interest
from agent_api.domain.reminders import DEFAULT_REMINDER_HOURS

MistakeCategory = Literal["grammar", "vocabulary", "spelling", "word_order", "pronunciation"]
# "alphabet" = cartão da trilha /alfabeto; não conta como erro do aluno.
CardCategory = MistakeCategory | Literal["alphabet"]


class LearnerProfile(BaseModel):
    """Perfil de um aluno em UM idioma: nível, interesses e streak são por idioma."""

    user_id: str
    language: Language
    display_name: str = ""
    level: CefrLevel = CefrLevel.A1
    interests: list[Interest] = Field(default_factory=list)
    interest_details: dict[Interest, list[str]] = Field(default_factory=dict)
    onboarded: bool = False
    voice_replies: bool = False  # preferência do usuário (vale para todos os idiomas)
    streak_days: int = 0
    last_mission_date: date | None = None
    alphabet_learned: int = 0  # símbolos já apresentados na trilha /alfabeto
    exam: str | None = None  # prova-alvo (código em domain/exams.py)


class Mistake(BaseModel):
    original: str = Field(description="Trecho exato que o aluno escreveu/falou")
    corrected: str = Field(description="Versão correta do trecho")
    category: MistakeCategory
    explanation_pt: str = Field(description="Explicação curta em português, 1 frase")


class CorrectionResult(BaseModel):
    has_mistakes: bool
    mistakes: list[Mistake] = Field(default_factory=list, max_length=3)
    natural_version: str | None = Field(
        default=None, description="Como um nativo diria, se diferente do corrigido"
    )


class ReviewCard(BaseModel):
    card_id: int | None = None
    user_id: str
    language: Language
    front: str  # ex.: 'Corrija: "I go to school yesterday"'
    back: str  # ex.: "I went to school yesterday"
    category: CardCategory = "grammar"
    symbol: str | None = None  # só cartões de alfabeto: o símbolo exibido
    box: int = 1
    lapses: int = 0  # quantas vezes errou; 3 erros pedem um macete
    due_at: datetime


class UserPrefs(BaseModel):
    """Preferências do usuário, valem para todos os idiomas."""

    active_language: Language | None = None
    voice_replies: bool = False
    reminder_hours: list[int] = Field(default_factory=lambda: list(DEFAULT_REMINDER_HOURS))
    last_reminder_at: datetime | None = None


class Mission(BaseModel):
    title: str
    task: str = Field(description="A tarefa no idioma estudado, adequada ao nível")
    hint_pt: str = Field(description="Dica curta em português")
    target_words: list[str] = Field(default_factory=list, max_length=5)
