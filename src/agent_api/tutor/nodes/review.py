from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final

from pydantic_graph import End

from agent_api.alphabet.curriculum import check_answer
from agent_api.analytics import event
from agent_api.domain.models import ReviewCard
from agent_api.domain.pending import Pending
from agent_api.domain.srs import needs_mnemonic, schedule_next
from agent_api.llm.agents import review_agent
from agent_api.tutor.mnemonic import leech_tip
from agent_api.tutor.state import Outcome, TutorContext, TutorNode, TutorState

NOTHING_TO_REVIEW: Final = "Nada para revisar hoje 🎉"

_NON_WORD: Final = re.compile(r"[^\w\s]")


def _normalize(text: str) -> str:
    return " ".join(_NON_WORD.sub("", text.lower()).split())


async def _is_correct(card: ReviewCard, state: TutorState) -> bool:
    """Alfabeto: correção determinística. Erros de escrita: comparação normalizada e, se
    divergir, o LLM julga."""
    if card.symbol is not None:
        return check_answer(card.language, card.symbol, state.text)

    if _normalize(state.text) == _normalize(card.back):
        return True

    context = state.context().model_copy(update={"card_front": card.front, "card_back": card.back})
    result = await review_agent.run(state.text, deps=context, usage=state.usage)

    return result.output.correct


def _ask(text: str, card: ReviewCard | None) -> End[Outcome]:
    """Pergunta (ou fim da revisão). Cartão de alfabeto leva a imagem do símbolo, sem legenda."""
    symbols = [card.symbol] if card is not None and card.symbol else []

    return End(
        Outcome(
            reply=text,
            pending=Pending(card_id=card.card_id if card else None),
            quiz_symbols=symbols,
        )
    )


@dataclass
class Review(TutorNode):
    """Revisão espaçada: corrige a resposta do cartão pendente e mostra o próximo vencido."""

    async def run(self, ctx: TutorContext) -> End[Outcome]:
        state, repo, now = ctx.state, ctx.deps.repository, ctx.deps.now
        pending_id = state.pending.card_id
        feedback = ""

        # "/revisar" com cartão pendente só repete a pergunta, não conta como resposta.
        if pending_id is not None and state.command == "review":
            card = await repo.get_card(pending_id)
            if card is not None:
                return _ask(card.front, card)

        if pending_id is not None and state.command != "review":
            card = await repo.get_card(pending_id)

            if card is not None:
                correct = await _is_correct(card, state)
                updated = schedule_next(card, correct=correct, now=now)
                await repo.update_card(updated)
                ctx.deps.events.append(event(state.learner, "card_reviewed", correct=correct))

                feedback = "✅ Correto!\n\n" if correct else f"❌ O certo era: {card.back}\n\n"
                if not correct and needs_mnemonic(updated):
                    feedback += f"{await leech_tip(updated, state)}\n\n"

        learner = state.learner
        next_card = await repo.next_due_card(learner.user_id, learner.language, now)

        if next_card is None:
            return _ask(feedback + NOTHING_TO_REVIEW, None)

        return _ask(feedback + next_card.front, next_card)
