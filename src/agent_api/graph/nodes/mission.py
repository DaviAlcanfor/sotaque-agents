from langchain_core.messages import AIMessage, SystemMessage
from langgraph.runtime import Runtime

from agent_api.domain.models import Mission
from agent_api.domain.streak import local_today
from agent_api.graph.state import CLEAR_PENDING, TutorContext, TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.mission import build_mission_prompt


def format_mission(mission: Mission) -> str:
    words = f"\nUse: {', '.join(mission.target_words)}" if mission.target_words else ""
    return f"🎯 Missão: {mission.title}\n{mission.task}{words}\n💡 {mission.hint_pt}"


async def mission_node(state: TutorState, runtime: Runtime[TutorContext]) -> dict[str, object]:
    llm = build_chat_model("structured").with_structured_output(Mission)
    mission = await llm.ainvoke([SystemMessage(build_mission_prompt(state["learner"]))])
    assert isinstance(mission, Mission)

    day = local_today(runtime.context.now)
    learner = state["learner"]
    await runtime.context.repository.add_mission(learner.user_id, learner.language, day, mission)
    text = format_mission(mission)
    # pending_card_id=None: pedir missão no meio de uma revisão abandona o cartão pendente
    return {"messages": [AIMessage(text)], "reply": text, **CLEAR_PENDING}
