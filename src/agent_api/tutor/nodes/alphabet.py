from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from pydantic_graph import End

from agent_api.alphabet.curriculum import (
    LESSON_BATCH,
    curriculum,
    has_alphabet_track,
    intro_pt,
    question_front,
)
from agent_api.domain.languages import LANGUAGES
from agent_api.domain.models import ReviewCard
from agent_api.tutor.state import Outcome, TutorContext, TutorNode

LATIN_REPLY: Final = (
    "{label} usa o alfabeto latino, o mesmo do português. Pode seguir com a conversa! 🎉"
)
ALL_SEEN: Final = "🎉 Você já viu todos os {total} símbolos! Use /revisar para fixar."


@dataclass
class Alphabet(TutorNode):
    """Lição determinística (sem LLM): apresenta o próximo lote e cria os cartões de prática.

    Sem `pending` no resultado: o comando abandona qualquer prática em andamento.
    """

    async def run(self, ctx: TutorContext) -> End[Outcome]:
        learner = ctx.state.learner
        language = learner.language

        if not has_alphabet_track(language):
            return End(Outcome(reply=LATIN_REPLY.format(label=LANGUAGES[language].label)))

        items = curriculum(language)
        start = learner.alphabet_learned
        batch = items[start : start + LESSON_BATCH]

        if not batch:
            return End(Outcome(reply=ALL_SEEN.format(total=len(items))))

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
                due_at=ctx.deps.now,  # já vence: /revisar pratica na hora
            )
            for item in batch
        ]
        await ctx.deps.repository.add_cards(cards)
        await ctx.deps.repository.save_profile(learner.model_copy(update={"alphabet_learned": end}))

        return End(
            Outcome(reply="\n\n".join(lines), lesson_symbols=[item.symbol for item in batch])
        )
