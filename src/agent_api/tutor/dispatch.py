from collections.abc import Awaitable, Callable
from typing import Final

from agent_api.domain.models import LearnerProfile
from agent_api.domain.pending import Pending
from agent_api.tutor.handlers.alphabet import handle_alphabet
from agent_api.tutor.handlers.conversation import handle_conversation
from agent_api.tutor.handlers.exam import handle_exam
from agent_api.tutor.handlers.mission import handle_mission
from agent_api.tutor.handlers.onboarding import handle_onboarding
from agent_api.tutor.handlers.quiz import handle_quiz
from agent_api.tutor.handlers.review import handle_review
from agent_api.tutor.handlers.session import handle_cancel
from agent_api.tutor.turn import Command, Outcome, Turn

Handler = Callable[[Turn], Awaitable[Outcome]]

_HANDLERS: Final[dict[str, Handler]] = {
    "onboarding": handle_onboarding,
    "review": handle_review,
    "mission": handle_mission,
    "alphabet": handle_alphabet,
    "quiz": handle_quiz,
    "exam": handle_exam,
    "cancel": handle_cancel,
    "converse": handle_conversation,
}
_COMMAND_ROUTES: Final = ("mission", "alphabet", "quiz", "exam", "cancel", "review")


def route(learner: LearnerProfile, command: Command, pending: Pending) -> str:
    """Roteamento determinístico: barato, previsível e testável sem LLM."""
    if not learner.onboarded:
        return "onboarding"
    # Comandos têm prioridade sobre um modo pendente (e o descartam; ver handlers).
    if command in _COMMAND_ROUTES:
        return command
    # Sem comando: a mensagem é a resposta do modo de prática pendente, se houver.
    if pending.exam is not None:
        return "exam"
    if pending.quiz is not None:
        return "quiz"
    if pending.card_id is not None:
        return "review"
    return "converse"


async def dispatch(turn: Turn) -> Outcome:
    return await _HANDLERS[route(turn.learner, turn.command, turn.pending)](turn)
