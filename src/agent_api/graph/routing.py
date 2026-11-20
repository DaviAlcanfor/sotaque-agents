from typing import Literal

from agent_api.graph.state import TutorState

Route = Literal["onboarding", "review", "mission", "alphabet", "correct"]


def route(state: TutorState) -> Route:
    """Roteamento determinístico: barato, previsível e testável sem LLM."""
    if not state["learner"].onboarded:
        return "onboarding"
    command = state.get("command", "none")
    # Comandos têm prioridade sobre um cartão pendente (e o descartam; ver nós).
    if command == "mission":
        return "mission"
    if command == "alphabet":
        return "alphabet"
    if command == "review" or state.get("pending_card_id") is not None:
        return "review"
    return "correct"
