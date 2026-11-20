from typing import Literal

from agent_api.graph.state import TutorState

Route = Literal["onboarding", "review", "mission", "correct"]


def route(state: TutorState) -> Route:
    """Roteamento determinístico: barato, previsível e testável sem LLM."""
    if not state["learner"].onboarded:
        return "onboarding"
    if state.get("pending_card_id") is not None or state.get("command") == "review":
        return "review"
    if state.get("command") == "mission":
        return "mission"
    return "correct"
