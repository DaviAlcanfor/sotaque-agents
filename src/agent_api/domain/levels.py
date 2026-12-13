from enum import StrEnum
from typing import Final


class CefrLevel(StrEnum):
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"


class Interest(StrEnum):
    MUSIC = "music"
    RAP = "rap"
    ROCK = "rock"
    KPOP = "kpop"
    BRAZILIAN_MUSIC = "brazilian_music"
    SERIES = "series"
    MOVIES = "movies"
    ANIME = "anime"
    BOOKS = "books"
    GAMES = "games"
    ESPORTS = "esports"
    FOOTBALL = "football"
    BASKETBALL = "basketball"
    FORMULA1 = "formula1"
    GYM = "gym"
    RUNNING = "running"
    MARTIAL_ARTS = "martial_arts"
    TRAVEL = "travel"
    FOOD = "food"
    COOKING = "cooking"
    COFFEE = "coffee"
    WORK = "work"
    CAREER = "career"
    BUSINESS = "business"
    FINANCE = "finance"
    TECH = "tech"
    PROGRAMMING = "programming"
    DATA = "data"
    AI = "ai"
    SCIENCE = "science"
    SPACE = "space"
    HISTORY = "history"
    PHILOSOPHY = "philosophy"
    PSYCHOLOGY = "psychology"
    ART = "art"
    DESIGN = "design"
    PHOTOGRAPHY = "photography"
    FASHION = "fashion"
    NATURE = "nature"
    PETS = "pets"
    CARS = "cars"
    SCHOOL = "school"
    UNIVERSITY = "university"
    EXCHANGE = "exchange"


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
