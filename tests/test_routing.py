from agent_api.domain.languages import Language
from agent_api.domain.models import LearnerProfile
from agent_api.graph.routing import route
from agent_api.graph.state import TutorState


def _state(*, onboarded: bool = True, **extra: object) -> TutorState:
    state: dict[str, object] = {
        "messages": [],
        "learner": LearnerProfile(user_id="u1", language=Language.FR, onboarded=onboarded),
        **extra,
    }
    return state  # type: ignore[return-value]  # TypedDict montado dinamicamente no teste


def test_not_onboarded_goes_to_onboarding() -> None:
    assert route(_state(onboarded=False, command="review")) == "onboarding"


def test_commands_and_pending_card() -> None:
    assert route(_state(command="review")) == "review"
    assert route(_state(command="none", pending_card_id=7)) == "review"
    assert route(_state(command="mission")) == "mission"


def test_default_is_correct() -> None:
    assert route(_state(command="none")) == "correct"
