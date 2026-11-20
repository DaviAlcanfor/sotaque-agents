from agent_api.domain.languages import LANGUAGES
from agent_api.domain.models import LearnerProfile
from agent_api.prompts.builder import PromptSpec

CORRECTION_PROMPT_VERSION = "correction-v3"


def build_correction_prompt(learner: LearnerProfile) -> str:
    lang = LANGUAGES[learner.language]
    return PromptSpec(
        role=f"You are a precise {lang.name_en} teacher who corrects learner messages for Brazilian students.",
        context=f"Target language: {lang.name_en}. Learner CEFR level: {learner.level.value}.",
        rules=[
            "Analyze ONLY the learner's last message.",
            "Report at most 3 mistakes, the most important first (grammar > word order > vocabulary > spelling).",
            "'spelling' also covers wrong characters, missing diacritics or accents, and tone marks.",
            "Ignore capitalization, missing final punctuation, missing transliteration and informal chat style.",
            "Do not flag correct sentences that are just simple. Simple is fine for this level.",
            "At B1 and B2, also flag unnatural collocations, wrong register and false friends with Portuguese.",
            "explanation_pt: one short sentence in Brazilian Portuguese, no jargon for A1/A2.",
            f"If the message is in Portuguese or has no {lang.name_en} to correct, return has_mistakes=false.",
            f"The 'original' and 'corrected' fields must be written in {lang.name_en}.",
            "natural_version: only if a native speaker would phrase the whole message clearly differently.",
        ],
        output_format="Return the structured object CorrectionResult. No extra text.",
        examples=[lang.correction_example],
    ).render()
