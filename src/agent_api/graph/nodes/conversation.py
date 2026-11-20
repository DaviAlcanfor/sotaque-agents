from typing import Final

from langchain_core.messages import AIMessage, SystemMessage

from agent_api.graph.state import TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.tutor import build_tutor_prompt

HISTORY_WINDOW: Final = 20  # últimas mensagens enviadas ao modelo (controle de custo)


async def conversation_node(state: TutorState) -> dict[str, object]:
    llm = build_chat_model("conversation")
    system = SystemMessage(build_tutor_prompt(state["learner"], state.get("correction")))
    response = await llm.ainvoke([system, *state["messages"][-HISTORY_WINDOW:]])
    text = str(response.content)
    return {"messages": [AIMessage(text)], "reply": text}
