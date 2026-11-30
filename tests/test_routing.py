import pytest

from agent_api.domain.languages import Language
from agent_api.domain.models import LearnerProfile
from agent_api.domain.pending import ExamPending, Pending, QuizState
from agent_api.tutor.dispatch import route
from agent_api.tutor.turn import Command

QUIZ = QuizState(card_id=1, correct="A", answer="x", left=3, score=1)
EXAM = ExamPending(section="writing", task="t")


def _learner(*, onboarded: bool = True) -> LearnerProfile:
    return LearnerProfile(user_id="u", language=Language.FR, onboarded=onboarded)


def test_not_onboarded_goes_to_onboarding() -> None:
    assert route(_learner(onboarded=False), "review", Pending()) == "onboarding"
    assert route(_learner(onboarded=False), "quiz", Pending()) == "onboarding"


@pytest.mark.parametrize("command", ["mission", "alphabet", "quiz", "exam", "cancel", "review"])
def test_each_command_routes_to_its_handler_even_with_a_pending_mode(command: Command) -> None:
    pending = Pending(card_id=1, quiz=QUIZ, exam=EXAM)
    assert route(_learner(), command, pending) == command


def test_plain_message_answers_the_pending_mode() -> None:
    assert route(_learner(), "none", Pending(exam=EXAM)) == "exam"
    assert route(_learner(), "none", Pending(quiz=QUIZ)) == "quiz"
    assert route(_learner(), "none", Pending(card_id=3)) == "review"
    assert route(_learner(), "none", Pending()) == "converse"
