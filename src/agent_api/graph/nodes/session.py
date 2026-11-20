from langchain_core.messages import AIMessage

from agent_api.graph.state import CLEAR_PENDING, TutorState

LEFT_PRACTICE = "Ok, saímos do modo prática. Pode mandar sua mensagem! 💬"


async def cancel_node(state: TutorState) -> dict[str, object]:
    """/sair: revisão, quiz e simulado são 'pegajosos'; este é o jeito de voltar à conversa."""
    return {"messages": [AIMessage(LEFT_PRACTICE)], "reply": LEFT_PRACTICE, **CLEAR_PENDING}
