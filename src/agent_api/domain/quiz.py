import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from agent_api.alphabet.curriculum import curriculum, find_item
from agent_api.domain.languages import Language
from agent_api.domain.models import ReviewCard

OPTION_COUNT: Final = 4
LETTERS: Final = "ABCD"


@dataclass(frozen=True, slots=True)
class QuizQuestion:
    prompt: str
    options: tuple[str, ...]
    correct_index: int

    @property
    def correct_letter(self) -> str:
        return LETTERS[self.correct_index]

    def render(self) -> str:
        lines = [f"{LETTERS[i]}) {option}" for i, option in enumerate(self.options)]

        return f"{self.prompt}\n\n" + "\n".join(lines)


def _alphabet_label(language: Language, symbol: str) -> str | None:
    item = find_item(language, symbol)
    if item is None:
        return None

    # Chinês: pinyin + significado (é a resposta que o aluno precisa saber); árabe: o nome.
    return f"{item.name} ({item.hint_pt})" if language is Language.ZH else item.name


def build_question(
    card: ReviewCard, pool: Sequence[ReviewCard], rng: random.Random
) -> QuizQuestion | None:
    """Múltipla escolha. Alfabeto: distratores do currículo. Erros: respostas de outros cartões."""
    if card.symbol is not None:
        correct = _alphabet_label(card.language, card.symbol)
        wrong_pool = [
            label
            for item in curriculum(card.language)
            if (label := _alphabet_label(card.language, item.symbol)) not in (None, correct)
        ]
        prompt = f"🔤 {card.symbol}\nQual é a resposta certa?"
    else:
        correct = card.back
        wrong_pool = sorted({c.back for c in pool if c.back != card.back and c.symbol is None})
        prompt = f"{card.front}\n\nQual é a versão correta?"
    wrong = list(dict.fromkeys(w for w in wrong_pool if w))
    if correct is None or len(wrong) < OPTION_COUNT - 1:
        return None

    options = [correct, *rng.sample(wrong, OPTION_COUNT - 1)]
    rng.shuffle(options)

    return QuizQuestion(prompt, tuple(options), options.index(correct))
