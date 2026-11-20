import pytest

from agent_api.api.turn import thread_id
from agent_api.domain.languages import LANGUAGES, Language, resolve_language
from agent_api.domain.models import CorrectionResult, LearnerProfile
from agent_api.prompts.correction import build_correction_prompt
from agent_api.prompts.mission import build_mission_prompt
from agent_api.prompts.onboarding import build_onboarding_prompt
from agent_api.prompts.tutor import build_tutor_prompt


@pytest.mark.parametrize("language", list(Language))
def test_every_prompt_is_built_for_its_language(language: Language) -> None:
    spec = LANGUAGES[language]
    learner = LearnerProfile(user_id="u1", language=language, display_name="Davi")

    tutor = build_tutor_prompt(learner, CorrectionResult(has_mistakes=False))
    assert spec.tutor_name in tutor and spec.name_en in tutor and spec.style_rule in tutor
    assert spec.dialogue_example in tutor
    assert spec.name_en in build_correction_prompt(learner)
    assert spec.name_en in build_mission_prompt(learner)
    assert spec.name_pt in build_onboarding_prompt(learner)


def test_chinese_and_arabic_require_romanization() -> None:
    assert "pinyin" in LANGUAGES[Language.ZH].style_rule
    assert "transliteration" in LANGUAGES[Language.AR].style_rule


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("francês", Language.FR),
        ("French", Language.FR),
        ("  /ZH ", Language.ZH),
        ("árabe", Language.AR),
        ("中文", Language.ZH),
        ("inglês", Language.EN),
        ("klingon", None),
    ],
)
def test_resolve_language(text: str, expected: Language | None) -> None:
    assert resolve_language(text) == expected


def test_each_language_has_its_own_thread() -> None:
    assert thread_id("u1", Language.FR) != thread_id("u1", Language.ZH)
