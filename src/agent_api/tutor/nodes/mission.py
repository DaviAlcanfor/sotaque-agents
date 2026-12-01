from __future__ import annotations

from dataclasses import dataclass

from pydantic_graph import End

from agent_api.domain.models import Mission as MissionPlan
from agent_api.domain.streak import local_today
from agent_api.llm.agents import mission_agent
from agent_api.tutor.state import Outcome, TutorContext, TutorNode


def format_mission(mission: MissionPlan) -> str:
    words = f"\nUse: {', '.join(mission.target_words)}" if mission.target_words else ""

    return f"🎯 Missão: {mission.title}\n{mission.task}{words}\n💡 {mission.hint_pt}"


@dataclass
class Mission(TutorNode):
    """Missão do dia. Sem `pending` no resultado: pedir missão abandona qualquer prática."""

    async def run(self, ctx: TutorContext) -> End[Outcome]:
        state = ctx.state
        learner = state.learner

        result = await mission_agent.run(deps=state.context(), usage=state.usage)
        mission = result.output

        day = local_today(ctx.deps.now)
        await ctx.deps.repository.add_mission(learner.user_id, learner.language, day, mission)

        return End(Outcome(reply=format_mission(mission)))
