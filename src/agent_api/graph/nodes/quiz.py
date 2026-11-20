import random
from typing import Final

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from agent_api.domain.models import ReviewCard
from agent_api.domain.quiz import LETTERS, QuizQuestion, build_question
from agent_api.domain.srs import needs_mnemonic, schedule_next
from agent_api.graph.nodes.memory import leech_tip
from agent_api.graph.state import CLEAR_PENDING, QuizState, TutorContext, TutorState

QUIZ_LENGTH: Final = 5
NO_QUESTIONS: Final = (
    "Ainda não dá para montar um quiz: preciso de mais cartões. "
    "Converse mais (os erros viram cartões) ou, em chinês/árabe, use /alfabeto."
)
HOW_TO_ANSWER: Final = "Responda com A, B, C ou D (ou /sair para parar)."


def _reply(text: str, **extra: object) -> dict[str, object]:
    return {"messages": [AIMessage(text)], "reply": text, **CLEAR_PENDING, **extra}


def _parse_choice(text: str) -> str | None:
    """Aceita 'b', 'B)', 'b.' ou '2'."""
    first = text.strip()[:1].upper()
    if first in LETTERS:
        return first
    if first.isdigit() and 1 <= int(first) <= len(LETTERS):
        return LETTERS[int(first) - 1]
    return None


async def _next_question(
    state: TutorState, runtime: Runtime[TutorContext], left: int
) -> tuple[ReviewCard, QuizQuestion] | None:
    """Prefere o cartão vencido; senão sorteia. Pula cartões sem distratores suficientes."""
    repo, learner = runtime.context.repository, state["learner"]
    cards = await repo.list_cards(learner.user_id, learner.language)
    due = await repo.next_due_card(learner.user_id, learner.language, runtime.context.now)
    rng = random.Random(
        f"{learner.user_id}:{learner.language}:{runtime.context.now.timestamp()}:{left}"
    )
    order = [due] if due else []
    order += rng.sample(
        [c for c in cards if not due or c.card_id != due.card_id], k=len(cards) - len(order)
    )
    for card in order:
        question = build_question(card, cards, rng)
        if question is not None:
            return card, question
    return None


async def quiz_node(state: TutorState, runtime: Runtime[TutorContext]) -> dict[str, object]:
    repo, now = runtime.context.repository, runtime.context.now
    quiz = state.get("pending_quiz")
    feedback, left, score = "", QUIZ_LENGTH, 0

    if quiz is not None and state.get("command") != "quiz":
        choice = _parse_choice(state["messages"][-1].text)
        if choice is None:  # resposta inválida: repete a regra e mantém a pergunta
            return {
                "messages": [AIMessage(HOW_TO_ANSWER)],
                "reply": HOW_TO_ANSWER,
                "pending_quiz": quiz,
                "pending_card_id": None,
                "pending_exam": None,
            }
        correct = choice == quiz["correct"]
        card = await repo.get_card(quiz["card_id"])
        feedback = (
            "✅ Correto!\n\n"
            if correct
            else f"❌ O certo era {quiz['correct']}) {quiz['answer']}\n\n"
        )
        if card is not None:
            updated = schedule_next(card, correct=correct, now=now)
            await repo.update_card(updated)
            if not correct and needs_mnemonic(updated):
                feedback += f"{await leech_tip(updated)}\n\n"
        score = quiz["score"] + int(correct)
        left = quiz["left"] - 1
        if left == 0:
            return _reply(f"{feedback}🏁 Fim do quiz! Você acertou {score}/{QUIZ_LENGTH}.")

    found = await _next_question(state, runtime, left)
    if found is None:
        return _reply(feedback + NO_QUESTIONS)
    card, question = found
    number = QUIZ_LENGTH - left + 1
    text = f"{feedback}❓ Pergunta {number}/{QUIZ_LENGTH}\n\n{question.render()}\n\n{HOW_TO_ANSWER}"
    next_quiz = QuizState(
        card_id=card.card_id or 0,
        correct=question.correct_letter,
        answer=question.options[question.correct_index],
        left=left,
        score=score,
    )
    return _reply(
        text,
        pending_quiz=next_quiz,
        quiz_symbols=[card.symbol] if card.symbol else [],
    )
