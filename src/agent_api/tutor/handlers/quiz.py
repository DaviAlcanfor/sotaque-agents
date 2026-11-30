import random
from typing import Final

from agent_api.domain.models import ReviewCard
from agent_api.domain.pending import Pending, QuizState
from agent_api.domain.quiz import LETTERS, QuizQuestion, build_question
from agent_api.domain.srs import needs_mnemonic, schedule_next
from agent_api.tutor.handlers.memory import leech_tip
from agent_api.tutor.turn import Outcome, Turn

QUIZ_LENGTH: Final = 5
NO_QUESTIONS: Final = (
    "Ainda não dá para montar um quiz: preciso de mais cartões. "
    "Converse mais (os erros viram cartões) ou, em chinês/árabe, use /alfabeto."
)
HOW_TO_ANSWER: Final = "Responda com A, B, C ou D (ou /sair para parar)."


def _parse_choice(text: str) -> str | None:
    """Aceita 'b', 'B)', 'b.' ou '2'."""
    first = text.strip()[:1].upper()
    if first in LETTERS:
        return first
    if first.isdigit() and 1 <= int(first) <= len(LETTERS):
        return LETTERS[int(first) - 1]
    return None


async def _next_question(turn: Turn, left: int) -> tuple[ReviewCard, QuizQuestion] | None:
    """Prefere o cartão vencido; senão sorteia. Pula cartões sem distratores suficientes."""
    repo, learner = turn.repository, turn.learner
    cards = await repo.list_cards(learner.user_id, learner.language)
    due = await repo.next_due_card(learner.user_id, learner.language, turn.now)
    rng = random.Random(f"{learner.user_id}:{learner.language}:{turn.now.timestamp()}:{left}")
    order = [due] if due else []
    order += rng.sample(
        [c for c in cards if not due or c.card_id != due.card_id], k=len(cards) - len(order)
    )
    for card in order:
        question = build_question(card, cards, rng)
        if question is not None:
            return card, question
    return None


async def handle_quiz(turn: Turn) -> Outcome:
    repo, now = turn.repository, turn.now
    quiz = turn.pending.quiz
    feedback, left, score = "", QUIZ_LENGTH, 0

    if quiz is not None and turn.command != "quiz":
        choice = _parse_choice(turn.text)
        if choice is None:  # resposta inválida: repete a regra e mantém a pergunta
            return Outcome(reply=HOW_TO_ANSWER, pending=Pending(quiz=quiz))
        correct = choice == quiz.correct
        card = await repo.get_card(quiz.card_id)
        feedback = (
            "✅ Correto!\n\n" if correct else f"❌ O certo era {quiz.correct}) {quiz.answer}\n\n"
        )
        if card is not None:
            updated = schedule_next(card, correct=correct, now=now)
            await repo.update_card(updated)
            if not correct and needs_mnemonic(updated):
                feedback += f"{await leech_tip(updated, turn.usage)}\n\n"
        score = quiz.score + int(correct)
        left = quiz.left - 1
        if left == 0:
            return Outcome(reply=f"{feedback}🏁 Fim do quiz! Você acertou {score}/{QUIZ_LENGTH}.")

    found = await _next_question(turn, left)
    if found is None:
        return Outcome(reply=feedback + NO_QUESTIONS)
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
    return Outcome(
        reply=text,
        pending=Pending(quiz=next_quiz),
        quiz_symbols=[card.symbol] if card.symbol else [],
    )
