from dataclasses import dataclass
from typing import Final, Literal

from agent_api.domain.languages import Language
from agent_api.domain.levels import CefrLevel

ExamSection = Literal["writing", "speaking", "reading", "vocabulary"]


@dataclass(frozen=True, slots=True)
class Exam:
    code: str
    language: Language
    name: str
    min_level: CefrLevel  # abaixo disso o treino funciona, mas a prova real é difícil demais
    style_hint: str  # descrição curta do estilo, usada no prompt (sem prometer formato oficial)


EXAMS: Final[dict[str, Exam]] = {
    "toefl": Exam(
        "toefl",
        Language.EN,
        "TOEFL iBT",
        CefrLevel.B2,
        "academic and campus contexts: emails, short academic discussions, interview-style "
        "speaking questions",
    ),
    "ielts": Exam(
        "ielts",
        Language.EN,
        "IELTS",
        CefrLevel.B1,
        "everyday and general-interest topics: describing information, giving opinions, "
        "speaking in short parts (personal questions, a talk, discussion)",
    ),
    "delf": Exam(
        "delf",
        Language.FR,
        "DELF",
        CefrLevel.A1,
        "production écrite (message, lettre, article court), production orale (monologue et "
        "échange), compréhension des écrits (textes courts)",
    ),
    "dele": Exam(
        "dele",
        Language.ES,
        "DELE",
        CefrLevel.A1,
        "expresión e interacción escritas y orales, comprensión de lectura (textos breves)",
    ),
    "cils": Exam(
        "cils",
        Language.IT,
        "CILS",
        CefrLevel.A1,
        "produzione scritta e orale, comprensione della lettura (testi brevi)",
    ),
    "hsk": Exam(
        "hsk",
        Language.ZH,
        "HSK",
        CefrLevel.A1,
        "HSK-style items at the matching level: sentence making, short writing with the "
        "required vocabulary, short reading",
    ),
}

SECTION_ALIASES: Final[dict[str, ExamSection]] = {
    "escrita": "writing",
    "writing": "writing",
    "fala": "speaking",
    "oral": "speaking",
    "speaking": "speaking",
    "leitura": "reading",
    "reading": "reading",
    "vocabulario": "vocabulary",
    "vocabulário": "vocabulary",
    "gramatica": "vocabulary",
    "gramática": "vocabulary",
    "vocabulary": "vocabulary",
}
DEFAULT_SECTION: Final[ExamSection] = "writing"
LEVEL_ORDER: Final = (CefrLevel.A1, CefrLevel.A2, CefrLevel.B1, CefrLevel.B2)


def exams_for(language: Language) -> list[Exam]:
    return [e for e in EXAMS.values() if e.language is language]


def below_recommended(level: CefrLevel, exam: Exam) -> bool:
    return LEVEL_ORDER.index(level) < LEVEL_ORDER.index(exam.min_level)
