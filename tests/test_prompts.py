import pytest

from agent_api.domain.languages import LANGUAGES, Language, resolve_language
from agent_api.domain.levels import LEVEL_GUIDANCE, CefrLevel
from agent_api.domain.models import LearnerProfile
from agent_api.llm.agents import (
    ALL_AGENTS,
    correction_agent,
    exam_task_agent,
    mission_agent,
    onboarding_agent,
    tutor_agent,
)
from agent_api.llm.factory import load_spec
from agent_api.prompts.context import prompt_context
from conftest import render_instructions


def _context(language: Language, level: CefrLevel = CefrLevel.A1):  # type: ignore[no-untyped-def]
    learner = LearnerProfile(user_id="u1", language=language, display_name="Davi", level=level)
    return prompt_context(learner)


def test_every_agent_is_loaded_from_its_yaml_with_a_role_and_version() -> None:
    assert len(ALL_AGENTS) == 10
    for agent in ALL_AGENTS:
        assert agent.name is not None
        metadata = load_spec(agent.name).metadata or {}
        assert metadata["role"] in ("conversation", "structured")
        assert metadata["version"]


@pytest.mark.parametrize("language", list(Language))
async def test_every_prompt_is_built_for_its_language(language: Language) -> None:
    spec = LANGUAGES[language]
    context = _context(language)

    tutor = await render_instructions(tutor_agent, context)

    assert spec.tutor_name in tutor and spec.name_en in tutor and spec.style_rule in tutor
    assert spec.dialogue_example in tutor
    assert "{{" not in tutor  # nenhuma variável ficou sem preencher
    assert spec.name_en in await render_instructions(correction_agent, context)
    assert spec.name_en in await render_instructions(mission_agent, context)
    assert spec.name_pt in await render_instructions(onboarding_agent, context)


@pytest.mark.parametrize("level", list(CefrLevel))
async def test_every_level_has_guidance_in_the_tutor_prompt(level: CefrLevel) -> None:
    tutor = await render_instructions(tutor_agent, _context(Language.FR, level))

    assert LEVEL_GUIDANCE[level] in tutor


async def test_tutor_prompt_switches_on_previous_corrections() -> None:
    context = _context(Language.FR)

    clean = await render_instructions(tutor_agent, context)
    corrected = await render_instructions(
        tutor_agent, context.model_copy(update={"had_mistakes": True})
    )

    assert "no relevant mistakes" in clean and "Do NOT correct" not in clean
    assert "Do NOT correct" in corrected


async def test_onboarding_mentions_the_alphabet_only_for_other_scripts() -> None:
    assert "/alfabeto" in await render_instructions(onboarding_agent, _context(Language.ZH))
    assert "/alfabeto" not in await render_instructions(onboarding_agent, _context(Language.FR))


async def test_exam_task_shows_only_the_chosen_section_rule() -> None:
    context = _context(Language.FR).model_copy(
        update={"exam_name": "DELF", "section": "reading", "section_reading": True}
    )

    prompt = await render_instructions(exam_task_agent, context)

    assert "DELF" in prompt and "comprehension questions" in prompt
    assert "voice note" not in prompt and "fill-in-the-blank" not in prompt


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
