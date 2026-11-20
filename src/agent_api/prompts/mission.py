from agent_api.domain.models import LearnerProfile
from agent_api.prompts.builder import PromptSpec

MISSION_PROMPT_VERSION = "mission-v1"


def build_mission_prompt(learner: LearnerProfile) -> str:
    return PromptSpec(
        role="You create short daily English speaking/writing missions for a Brazilian learner.",
        context=(
            f"CEFR level: {learner.level.value}\n"
            f"Interests: {', '.join(i.value for i in learner.interests) or 'general'}"
        ),
        rules=[
            "The mission is ONE task the learner can finish in 1-3 sentences.",
            "task_en: simple English for the level, tied to one of the interests.",
            "hint_pt: one short sentence in Brazilian Portuguese with a useful hint.",
            "target_words: 3-5 useful words or phrases for the task.",
        ],
        output_format="Return the structured object Mission. No extra text.",
        examples=[
            "Interest: games -> title: My favorite game; "
            "task_en: Describe your favorite game in 3 sentences."
        ],
    ).render()
