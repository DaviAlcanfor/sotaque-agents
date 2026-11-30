from pydantic_ai import Agent

from agent_api.domain.models import Mission
from agent_api.domain.streak import local_today
from agent_api.llm.factory import LlmCall, run_agent
from agent_api.prompts.mission import build_mission_prompt
from agent_api.tutor.turn import Outcome, Turn

mission_agent = Agent(output_type=Mission, name="mission")


def format_mission(mission: Mission) -> str:
    words = f"\nUse: {', '.join(mission.target_words)}" if mission.target_words else ""
    return f"🎯 Missão: {mission.title}\n{mission.task}{words}\n💡 {mission.hint_pt}"


async def handle_mission(turn: Turn) -> Outcome:
    call = LlmCall("structured", build_mission_prompt(turn.learner))
    mission = await run_agent(mission_agent, call, turn.usage)
    learner = turn.learner
    await turn.repository.add_mission(
        learner.user_id, learner.language, local_today(turn.now), mission
    )
    # Outcome sem pending: pedir missão no meio de uma prática abandona o modo pendente
    return Outcome(reply=format_mission(mission))
