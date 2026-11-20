from agent_api.domain.languages import LANGUAGES
from agent_api.domain.levels import LEVEL_GUIDANCE
from agent_api.domain.models import LearnerProfile
from agent_api.prompts.builder import PromptSpec

MISSION_PROMPT_VERSION = "mission-v3"


def build_mission_prompt(learner: LearnerProfile) -> str:
    lang = LANGUAGES[learner.language]
    return PromptSpec(
        role=f"You create short daily {lang.name_en} speaking/writing missions for a Brazilian learner.",
        context=(
            f"Target language: {lang.name_en}\n"
            f"CEFR level: {learner.level.value}\n"
            f"Level guidance: {LEVEL_GUIDANCE[learner.level]}\n"
            f"Interests: {', '.join(i.value for i in learner.interests) or 'general'}"
        ),
        rules=[
            "The mission is ONE task the learner can finish in a few sentences (more at B1/B2).",
            f"task: simple {lang.name_en} for the level, tied to one of the interests. {lang.style_rule}",
            "title: a short title in Portuguese.",
            "hint_pt: one short sentence in Brazilian Portuguese with a useful hint.",
            f"target_words: 3-5 useful {lang.name_en} words or phrases for the task.",
        ],
        output_format="Return the structured object Mission. No extra text.",
    ).render()
