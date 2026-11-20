from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime

from agent_api.domain.models import CorrectionResult
from agent_api.domain.srs import cards_from_mistakes
from agent_api.graph.state import TutorContext, TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.correction import build_correction_prompt


async def correction_node(state: TutorState, runtime: Runtime[TutorContext]) -> dict[str, object]:
    last = state["messages"][-1]
    if not isinstance(last, HumanMessage):
        return {"correction": None}

    llm = build_chat_model("structured").with_structured_output(CorrectionResult)
    result = await llm.ainvoke([SystemMessage(build_correction_prompt(state["learner"])), last])
    assert isinstance(result, CorrectionResult)

    if result.has_mistakes:
        cards = cards_from_mistakes(state["learner"].user_id, result.mistakes, runtime.context.now)
        await runtime.context.repository.add_cards(cards)
    return {"correction": result}
