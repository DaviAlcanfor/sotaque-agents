from typing import Final

from agent_api.tutor.turn import Outcome, Turn

LEFT_PRACTICE: Final = "Ok, saímos do modo prática. Pode mandar sua mensagem! 💬"


async def handle_cancel(turn: Turn) -> Outcome:
    """/sair: revisão, quiz e simulado são 'pegajosos'; este é o jeito de voltar à conversa."""
    return Outcome(reply=LEFT_PRACTICE)
