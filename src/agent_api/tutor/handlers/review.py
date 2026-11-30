import re
from typing import Final

from pydantic import BaseModel
from pydantic_ai import Agent

from agent_api.alphabet.curriculum import check_answer
from agent_api.domain.models import ReviewCard
from agent_api.domain.pending import Pending
from agent_api.domain.srs import needs_mnemonic, schedule_next
from agent_api.llm.factory import LlmCall, run_agent
from agent_api.prompts.review import build_review_prompt
from agent_api.tutor.handlers.memory import leech_tip
from agent_api.tutor.turn import Outcome, Turn

NOTHING_TO_REVIEW: Final = "Nada para revisar hoje 🎉"
_NON_WORD: Final = re.compile(r"[^\w\s]")


class Verdict(BaseModel):
    correct: bool


def _normalize(text: str) -> str:
    return " ".join(_NON_WORD.sub("", text.lower()).split())


verdict_agent = Agent(output_type=Verdict, name="review-verdict")


async def _is_correct(card: ReviewCard, turn: Turn) -> bool:
    """Alfabeto: correção determinística. Erros de escrita: comparação normalizada e, se
    divergir, o LLM julga."""
    if card.symbol is not None:
        return check_answer(card.language, card.symbol, turn.text)
    if _normalize(turn.text) == _normalize(card.back):
        return True
    call = LlmCall(
        "structured",
        turn.text,
        instructions=build_review_prompt(card.language, card.front, card.back),
    )
    return (await run_agent(verdict_agent, call, turn.usage)).correct


def _ask(text: str, card: ReviewCard | None) -> Outcome:
    """Pergunta (ou fim da revisão). Cartão de alfabeto leva a imagem do símbolo, sem legenda."""
    quiz = [card.symbol] if card is not None and card.symbol else []
    return Outcome(
        reply=text,
        pending=Pending(card_id=card.card_id if card else None),
        quiz_symbols=quiz,
    )


async def handle_review(turn: Turn) -> Outcome:
    repo = turn.repository
    pending_id = turn.pending.card_id
    feedback = ""

    # "/revisar" com cartão pendente só repete a pergunta, não conta como resposta.
    if pending_id is not None and turn.command != "review":
        card = await repo.get_card(pending_id)
        if card is not None:
            correct = await _is_correct(card, turn)
            updated = schedule_next(card, correct=correct, now=turn.now)
            await repo.update_card(updated)
            feedback = "✅ Correto!\n\n" if correct else f"❌ O certo era: {card.back}\n\n"
            if not correct and needs_mnemonic(updated):
                feedback += f"{await leech_tip(updated, turn.usage)}\n\n"
    elif pending_id is not None:
        card = await repo.get_card(pending_id)
        if card is not None:
            return _ask(card.front, card)

    learner = turn.learner
    nxt = await repo.next_due_card(learner.user_id, learner.language, turn.now)
    if nxt is None:
        return _ask(feedback + NOTHING_TO_REVIEW, None)
    return _ask(feedback + nxt.front, nxt)
