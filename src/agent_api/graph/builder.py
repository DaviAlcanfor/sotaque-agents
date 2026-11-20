from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agent_api.graph.nodes.alphabet import alphabet_node
from agent_api.graph.nodes.conversation import conversation_node
from agent_api.graph.nodes.correction import correction_node
from agent_api.graph.nodes.mission import mission_node
from agent_api.graph.nodes.onboarding import onboarding_node
from agent_api.graph.nodes.review import review_node
from agent_api.graph.routing import route
from agent_api.graph.state import TutorContext, TutorState

TutorGraph = CompiledStateGraph[TutorState, TutorContext, TutorState, TutorState]


def build_graph(checkpointer: BaseCheckpointSaver[str]) -> TutorGraph:
    graph = StateGraph(TutorState, context_schema=TutorContext)
    graph.add_node("onboarding", onboarding_node)
    graph.add_node("correct", correction_node)
    graph.add_node("converse", conversation_node)
    graph.add_node("review", review_node)
    graph.add_node("mission", mission_node)
    graph.add_node("alphabet", alphabet_node)

    graph.add_conditional_edges(START, route)
    graph.add_edge("correct", "converse")
    for terminal in ("onboarding", "converse", "review", "mission", "alphabet"):
        graph.add_edge(terminal, END)

    return graph.compile(checkpointer=checkpointer)
