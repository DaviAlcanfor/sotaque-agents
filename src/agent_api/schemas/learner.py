from pydantic import BaseModel

from agent_api.domain.languages import Language
from agent_api.domain.levels import CefrLevel, Interest


class LearnerProfileOut(BaseModel):
    user_id: str
    language: Language
    display_name: str
    level: CefrLevel
    interests: list[Interest]
    onboarded: bool
    voice_replies: bool
    streak_days: int


class PreferencesIn(BaseModel):
    voice_replies: bool


class ProgressOut(BaseModel):
    language_label: str  # ex.: "🇫🇷 Francês"; o gateway só exibe
    level: CefrLevel
    streak_days: int
    mistakes_by_category: dict[str, int]
    next_goal: str
    alphabet_progress: str | None = None  # ex.: "6/28"; só idiomas com trilha de alfabeto
