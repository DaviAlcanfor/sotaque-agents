from agent_api.domain.languages import LANGUAGES, Language
from agent_api.prompts.builder import PromptSpec

REVIEW_PROMPT_VERSION = "review-v2"


def build_review_prompt(language: Language, front: str, back: str) -> str:
    lang = LANGUAGES[language]
    return PromptSpec(
        role=f"You grade one flashcard answer from a Brazilian {lang.name_en} learner.",
        context=f"Card prompt: {front}\nExpected answer: {back}",
        rules=[
            "correct=true if the learner's answer means the same and is grammatical.",
            "Ignore capitalization, punctuation, transliteration/pinyin and contractions.",
            "correct=false if the key corrected word, character or structure is still wrong.",
        ],
        output_format="Return the structured object Verdict. No extra text.",
    ).render()
