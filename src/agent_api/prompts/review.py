from agent_api.prompts.builder import PromptSpec

REVIEW_PROMPT_VERSION = "review-v1"


def build_review_prompt(front: str, back: str) -> str:
    return PromptSpec(
        role="You grade one flashcard answer from a Brazilian English learner.",
        context=f"Card prompt: {front}\nExpected answer: {back}",
        rules=[
            "correct=true if the learner's answer means the same and is grammatical English.",
            "Ignore capitalization, punctuation and contractions (I'm = I am).",
            "correct=false if the key corrected word or structure is still wrong.",
        ],
        output_format="Return the structured object Verdict. No extra text.",
    ).render()
