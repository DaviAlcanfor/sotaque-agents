from typing import Literal

from agent_api.graph.state import TutorState

Route = Literal["onboarding", "review", "mission", "alphabet", "quiz", "exam", "cancel", "correct"]


def route(state: TutorState) -> Route:
    """Roteamento determinístico: barato, previsível e testável sem LLM."""
    if not state["learner"].onboarded:
        return "onboarding"
    command = state.get("command", "none")
    # Comandos têm prioridade sobre um cartão pendente (e o descartam; ver nós).
    if command in ("mission", "alphabet", "quiz", "exam", "cancel", "review"):
        return command
    # Sem comando: a mensagem é a resposta do modo de prática pendente, se houver.
    if state.get("pending_exam") is not None:
        return "exam"
    if state.get("pending_quiz") is not None:
        return "quiz"
    if state.get("pending_card_id") is not None:
        return "review"
    return "correct"
