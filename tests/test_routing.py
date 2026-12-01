from datetime import UTC, datetime

import pytest
from pydantic_graph import BaseNode, GraphRunContext

from agent_api.domain.languages import Language
from agent_api.domain.models import LearnerProfile
from agent_api.domain.pending import ExamPending, Pending, QuizState
from agent_api.tutor.graph import Route, tutor_graph
from agent_api.tutor.state import Command, TutorDeps, TutorState

QUIZ = QuizState(card_id=1, correct="A", answer="x", left=3, score=1)
EXAM = ExamPending(section="writing", task="t")


async def _route(command: Command, pending: Pending, *, onboarded: bool = True) -> str:
    learner = LearnerProfile(user_id="u", language=Language.FR, onboarded=onboarded)
    state = TutorState(
        learner=learner,
        text="",
        command=command,
        command_arg="",
        pending=pending,
        history=[],
    )
    deps = TutorDeps(repository=None, now=datetime.now(UTC))  # type: ignore[arg-type]

    node: BaseNode[TutorState, TutorDeps, object] = await Route().run(
        GraphRunContext(state=state, deps=deps)
    )
    return type(node).__name__


async def test_not_onboarded_goes_to_onboarding() -> None:
    assert await _route("review", Pending(), onboarded=False) == "Onboarding"
    assert await _route("quiz", Pending(), onboarded=False) == "Onboarding"


@pytest.mark.parametrize(
    ("command", "node"),
    [
        ("mission", "Mission"),
        ("alphabet", "Alphabet"),
        ("quiz", "Quiz"),
        ("exam", "Exam"),
        ("cancel", "Cancel"),
        ("review", "Review"),
    ],
)
async def test_each_command_routes_to_its_node_even_with_a_pending_mode(
    command: Command, node: str
) -> None:
    pending = Pending(card_id=1, quiz=QUIZ, exam=EXAM)

    assert await _route(command, pending) == node


async def test_plain_message_answers_the_pending_mode() -> None:
    assert await _route("none", Pending(exam=EXAM)) == "Exam"
    assert await _route("none", Pending(quiz=QUIZ)) == "Quiz"
    assert await _route("none", Pending(card_id=3)) == "Review"
    assert await _route("none", Pending()) == "Correct"


def test_graph_diagram_has_every_node() -> None:
    diagram = tutor_graph.render()

    for node in ("Route", "Onboarding", "Correct", "Converse", "Review", "Quiz", "Exam"):
        assert node in diagram
