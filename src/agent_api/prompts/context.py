from pydantic import BaseModel

from agent_api.domain.languages import LANGUAGES, AlphabetKind
from agent_api.domain.levels import LEVEL_GUIDANCE, Interest
from agent_api.domain.models import LearnerProfile


class PromptContext(BaseModel):
    """Variáveis que os templates dos agentes (`prompts/*.yaml`) podem usar.

    É o `deps` de todos os agentes: o Pydantic AI valida, ao carregar o YAML, que cada
    `{{variavel}}` existe aqui.
    """

    # idioma
    language: str
    language_pt: str
    tutor_name: str
    style_rule: str
    dialogue_example: str
    correction_example: str
    different_alphabet: bool

    # aluno
    learner_name: str
    level: str
    level_guidance: str
    interests: str
    valid_interests: str

    # conversa
    had_mistakes: bool = False

    # simulado de prova
    exam_name: str = ""
    exam_style: str = ""
    exam_task: str = ""
    section: str = ""
    section_writing: bool = False
    section_speaking: bool = False
    section_reading: bool = False
    section_vocabulary: bool = False

    # cartão de revisão
    card_front: str = ""
    card_back: str = ""


def _interest(learner: LearnerProfile, interest: Interest) -> str:
    """ "games" ou, quando o aluno disse quais, "games (Elden Ring, Minecraft)"."""
    details = ", ".join(learner.interest_details.get(interest, []))
    return f"{interest.value} ({details})" if details else interest.value


def prompt_context(learner: LearnerProfile) -> PromptContext:
    """Contexto base do aluno; cada passo completa o que precisa com `model_copy(update=...)`."""
    spec = LANGUAGES[learner.language]

    return PromptContext(
        language=spec.name_en,
        language_pt=spec.name_pt,
        tutor_name=spec.tutor_name,
        style_rule=spec.style_rule,
        dialogue_example=spec.dialogue_example,
        correction_example=spec.correction_example,
        different_alphabet=spec.alphabet is AlphabetKind.DIFFERENT,
        learner_name=learner.display_name,
        level=learner.level.value,
        level_guidance=LEVEL_GUIDANCE[learner.level],
        interests=", ".join(map(lambda i: _interest(learner, i), learner.interests)),
        valid_interests=", ".join(interest.value for interest in Interest),
    )
