from typing import Final

from agent_api.alphabet.curriculum import (
    LESSON_BATCH,
    curriculum,
    has_alphabet_track,
    intro_pt,
    question_front,
)
from agent_api.domain.languages import LANGUAGES
from agent_api.domain.models import ReviewCard
from agent_api.tutor.turn import Outcome, Turn

LATIN_REPLY: Final = (
    "{label} usa o alfabeto latino, o mesmo do português. Pode seguir com a conversa! 🎉"
)
ALL_SEEN: Final = "🎉 Você já viu todos os {total} símbolos! Use /revisar para fixar."


async def handle_alphabet(turn: Turn) -> Outcome:
    """Lição determinística (sem LLM): apresenta o próximo lote e cria os cartões de prática."""
    learner = turn.learner
    language = learner.language
    # Outcome sem pending: o comando abandona qualquer prática em andamento
    if not has_alphabet_track(language):
        return Outcome(reply=LATIN_REPLY.format(label=LANGUAGES[language].label))

    items = curriculum(language)
    start = learner.alphabet_learned
    batch = items[start : start + LESSON_BATCH]
    if not batch:
        return Outcome(reply=ALL_SEEN.format(total=len(items)))

    end = start + len(batch)
    lines = [f"📖 Símbolos {start + 1}–{end} de {len(items)}"]
    if start == 0:
        lines.insert(0, intro_pt(language))
    lines.append(
        "Veja as imagens abaixo. Quando quiser, /alfabeto traz os próximos"
        if end < len(items)
        else "Esses são os últimos! Use /revisar para praticar."
    )

    cards = [
        ReviewCard(
            user_id=learner.user_id,
            language=language,
            front=question_front(language, item),
            back=item.back,
            category="alphabet",
            symbol=item.symbol,
            due_at=turn.now,  # já vence: /revisar pratica na hora
        )
        for item in batch
    ]
    await turn.repository.add_cards(cards)
    await turn.repository.save_profile(learner.model_copy(update={"alphabet_learned": end}))
    return Outcome(reply="\n\n".join(lines), lesson_symbols=[item.symbol for item in batch])
