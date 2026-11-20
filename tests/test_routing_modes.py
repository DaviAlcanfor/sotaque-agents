import pytest

from agent_api.domain.languages import Language
from agent_api.domain.models import LearnerProfile
from agent_api.graph.routing import route
from agent_api.graph.state import TutorState

QUIZ = {"card_id": 1, "correct": "A", "answer": "x", "left": 3, "score": 1}
EXAM = {"section": "writing", "task": "t"}


def _state(**extra: object) -> TutorState:
    state: dict[str, object] = {
        "messages": [],
        "learner": LearnerProfile(user_id="u", language=Language.FR, onboarded=True),
        **extra,
    }
    return state  # type: ignore[return-value]


@pytest.mark.parametrize("command", ["mission", "alphabet", "quiz", "exam", "cancel", "review"])
def test_each_command_routes_to_its_node_even_with_a_pending_mode(command: str) -> None:
    pending = {"pending_card_id": 1, "pending_quiz": QUIZ, "pending_exam": EXAM}
    assert route(_state(command=command, **pending)) == command


def test_plain_message_answers_the_pending_mode() -> None:
    assert route(_state(command="none", pending_exam=EXAM)) == "exam"
    assert route(_state(command="none", pending_quiz=QUIZ)) == "quiz"
    assert route(_state(command="none", pending_card_id=3)) == "review"
    assert route(_state(command="none")) == "correct"


def test_onboarding_still_comes_first() -> None:
    state = _state(command="quiz")
    state["learner"] = LearnerProfile(user_id="u", language=Language.FR, onboarded=False)
    assert route(state) == "onboarding"
