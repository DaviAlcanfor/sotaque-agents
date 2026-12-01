from __future__ import annotations

from dataclasses import dataclass

from pydantic_graph import End

from agent_api.domain.models import CorrectionResult
from agent_api.domain.srs import cards_from_mistakes
from agent_api.llm.agents import correction_agent, tutor_agent
from agent_api.llm.factory import to_model_messages
from agent_api.tutor.state import Outcome, TutorContext, TutorNode


@dataclass
class Correct(TutorNode):
    """Corrige só a última mensagem e transforma os erros em cartões de revisão."""

    async def run(self, ctx: TutorContext) -> Converse:
        state = ctx.state

        result = await correction_agent.run(state.text, deps=state.context(), usage=state.usage)
        correction = result.output

        if correction.has_mistakes:
            cards = cards_from_mistakes(state.learner, correction.mistakes, ctx.deps.now)
            await ctx.deps.repository.add_cards(cards)

        return Converse(correction)


@dataclass
class Converse(TutorNode):
    """Continua a conversa sem corrigir de novo o que o passo anterior já corrigiu."""

    correction: CorrectionResult

    async def run(self, ctx: TutorContext) -> End[Outcome]:
        state = ctx.state
        context = state.context().model_copy(update={"had_mistakes": self.correction.has_mistakes})

        result = await tutor_agent.run(
            state.text,
            deps=context,
            message_history=to_model_messages(state.history),
            usage=state.usage,
        )

        return End(Outcome(reply=result.output, correction=self.correction))
