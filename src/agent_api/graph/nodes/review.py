import re
from typing import Final

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from pydantic import BaseModel

from agent_api.alphabet.curriculum import check_answer
from agent_api.domain.models import ReviewCard
from agent_api.domain.srs import needs_mnemonic, schedule_next
from agent_api.graph.nodes.memory import leech_tip
from agent_api.graph.state import CLEAR_PENDING, TutorContext, TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.review import build_review_prompt

NOTHING_TO_REVIEW: Final = "Nada para revisar hoje 🎉"
_NON_WORD: Final = re.compile(r"[^\w\s]")


class Verdict(BaseModel):
    correct: bool


def _normalize(text: str) -> str:
    return " ".join(_NON_WORD.sub("", text.lower()).split())


async def _is_correct(card: ReviewCard, answer: str) -> bool:
    """Alfabeto: correção determinística. Erros de escrita: comparação normalizada e, se
    divergir, o LLM julga."""
    if card.symbol is not None:
        return check_answer(card.language, card.symbol, answer)
    if _normalize(answer) == _normalize(card.back):
        return True
    llm = build_chat_model("structured").with_structured_output(Verdict)
    verdict = await llm.ainvoke(
        [
            SystemMessage(build_review_prompt(card.language, card.front, card.back)),
            HumanMessage(answer),
        ]
    )
    assert isinstance(verdict, Verdict)
    return verdict.correct


def _ask(text: str, card: ReviewCard | None) -> dict[str, object]:
    """Pergunta (ou fim da revisão). Cartão de alfabeto leva a imagem do símbolo, sem legenda."""
    quiz = [card.symbol] if card is not None and card.symbol else []
    return {
        "messages": [AIMessage(text)],
        "reply": text,
        **CLEAR_PENDING,
        "pending_card_id": card.card_id if card else None,
        "quiz_symbols": quiz,
    }


async def review_node(state: TutorState, runtime: Runtime[TutorContext]) -> dict[str, object]:
    repo = runtime.context.repository
    now = runtime.context.now
    pending_id = state.get("pending_card_id")
    feedback = ""

    # "/revisar" com cartão pendente só repete a pergunta, não conta como resposta.
    if pending_id is not None and state.get("command") != "review":
        card = await repo.get_card(pending_id)
        answer = state["messages"][-1].text
        if card is not None:
            correct = await _is_correct(card, answer)
            updated = schedule_next(card, correct=correct, now=now)
            await repo.update_card(updated)
            feedback = "✅ Correto!\n\n" if correct else f"❌ O certo era: {card.back}\n\n"
            if not correct and needs_mnemonic(updated):
                feedback += f"{await leech_tip(updated)}\n\n"
    elif pending_id is not None:
        card = await repo.get_card(pending_id)
        if card is not None:
            return _ask(card.front, card)

    learner = state["learner"]
    nxt = await repo.next_due_card(learner.user_id, learner.language, now)
    if nxt is None:
        return _ask(feedback + NOTHING_TO_REVIEW, None)
    return _ask(feedback + nxt.front, nxt)
