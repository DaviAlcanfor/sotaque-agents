from agent_api.domain.languages import LANGUAGES
from agent_api.domain.models import ReviewCard
from agent_api.prompts.builder import PromptSpec

MEMORY_PROMPT_VERSION = "memory-v1"


def build_mnemonic_prompt(card: ReviewCard) -> str:
    """Macete de palavra-chave para um item que o aluno já errou várias vezes."""
    lang = LANGUAGES[card.language]
    return PromptSpec(
        role=f"You write one short memory aid (keyword method) for a Brazilian {lang.name_en} learner.",
        context=f"Item the learner keeps forgetting: {card.back}\nQuestion it came from: {card.front}",
        rules=[
            "Keyword method: pick a Brazilian Portuguese word that SOUNDS like the target word or sound.",
            "Then describe ONE vivid, odd, concrete scene where that keyword interacts with the meaning.",
            "For a letter or character: link its SHAPE to a concrete object, or break the character into parts and tell a tiny story.",
            "For a grammar fix: give a 5-word rhyme or a vivid contrast, not a rule list.",
            "Write in Brazilian Portuguese, at most 2 short sentences, no markdown.",
            "Never invent etymologies or claim facts about the language; the aid only has to be memorable.",
        ],
        output_format="Return the structured object Mnemonic. No extra text.",
    ).render()
