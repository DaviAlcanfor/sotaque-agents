from enum import StrEnum
from typing import Final


class CefrLevel(StrEnum):
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"


class Interest(StrEnum):
    SCHOOL = "school"
    GAMES = "games"
    MUSIC = "music"
    SERIES = "series"
    TRAVEL = "travel"
    WORK = "work"
    TECH = "tech"


# Orientação por nível, usada nos prompts de tutor, correção e missão.
LEVEL_GUIDANCE: Final[dict[CefrLevel, str]] = {
    CefrLevel.A1: (
        "A1: very short sentences (about 8 words), present tense, the most common everyday words. "
        "Reply in 1-2 sentences."
    ),
    CefrLevel.A2: (
        "A2: short, simple sentences; present, simple past and near future; everyday topics. "
        "Reply in 1-3 sentences."
    ),
    CefrLevel.B1: (
        "B1: connected sentences; talk about experiences, plans and opinions; common tenses and "
        "basic conditionals; a few common idioms. Reply in 2-4 sentences."
    ),
    CefrLevel.B2: (
        "B2: natural, fluent speech with idioms and nuance; complex sentences and abstract "
        "topics; ask 'why' and 'what if' follow-ups to push the learner. Reply in 3-5 sentences."
    ),
}
