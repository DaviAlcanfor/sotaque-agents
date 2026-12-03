from __future__ import annotations

from dataclasses import dataclass

from pydantic_graph import End

from agent_api.analytics import event
from agent_api.llm.agents import onboarding_agent
from agent_api.llm.factory import to_model_messages
from agent_api.tutor.state import Outcome, TutorContext, TutorNode


@dataclass
class Onboarding(TutorNode):
    """Coleta nome, nível e interesses em português, uma pergunta por vez."""

    async def run(self, ctx: TutorContext) -> End[Outcome]:
        state = ctx.state

        result = await onboarding_agent.run(
            state.text,
            deps=state.context(),
            message_history=to_model_messages(state.history),
            usage=state.usage,
        )
        step = result.output

        learner = state.learner
        updated = learner.model_copy(
            update={
                "display_name": step.display_name or learner.display_name,
                "level": step.level or learner.level,
                "interests": step.interests or learner.interests,
                "onboarded": step.is_complete,
            }
        )
        await ctx.deps.repository.save_profile(updated)
        if step.is_complete and not learner.onboarded:
            ctx.deps.events.append(event(updated, "onboarding_done"))

        return End(Outcome(reply=step.reply_pt, pending=state.pending))
