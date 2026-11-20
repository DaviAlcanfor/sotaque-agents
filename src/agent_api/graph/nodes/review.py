import re
from typing import Final

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from pydantic import BaseModel

from agent_api.domain.models import ReviewCard
from agent_api.domain.srs import schedule_next
from agent_api.graph.state import TutorContext, TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.review import build_review_prompt

NOTHING_TO_REVIEW: Final = "Nada para revisar hoje 🎉"
_NON_WORD: Final = re.compile(r"[^\w\s]")


class Verdict(BaseModel):
    correct: bool


def _normalize(text: str) -> str:
    return " ".join(_NON_WORD.sub("", text.lower()).split())


async def _is_correct(card: ReviewCard, answer: str) -> bool:
    """Comparação normalizada primeiro; o LLM só entra quando as strings divergem."""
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


def _done(text: str, pending: int | None) -> dict[str, object]:
    return {"messages": [AIMessage(text)], "reply": text, "pending_card_id": pending}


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
            await repo.update_card(schedule_next(card, correct=correct, now=now))
            feedback = "✅ Correto!\n\n" if correct else f"❌ O certo era: {card.back}\n\n"
        pending_id = None
    elif pending_id is not None:
        card = await repo.get_card(pending_id)
        if card is not None:
            return _done(card.front, pending_id)
        pending_id = None

    learner = state["learner"]
    nxt = await repo.next_due_card(learner.user_id, learner.language, now)
    if nxt is None:
        return _done(feedback + NOTHING_TO_REVIEW, None)
    return _done(feedback + nxt.front, nxt.card_id)
