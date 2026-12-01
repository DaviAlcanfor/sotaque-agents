from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from pydantic_graph import End

from agent_api.tutor.state import Outcome, TutorContext, TutorNode

LEFT_PRACTICE: Final = "Ok, saímos do modo prática. Pode mandar sua mensagem! 💬"


@dataclass
class Cancel(TutorNode):
    """/sair: revisão, quiz e simulado são 'pegajosos'; este é o jeito de voltar à conversa."""

    async def run(self, ctx: TutorContext) -> End[Outcome]:
        return End(Outcome(reply=LEFT_PRACTICE))
