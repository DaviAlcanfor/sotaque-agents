"""Grafo do tutor (pydantic-graph). Uma execução por mensagem do aluno.

    Route → Onboarding
          → Correct → Converse
          → Review | Quiz | Exam | Mission | Alphabet | Cancel

O estado entre mensagens (modo pendente e histórico) fica no Postgres; o grafo só decide
e executa a rodada atual: `tutor_graph.run(inputs=Route(), state=..., deps=...)`.
`print(tutor_graph)` mostra o diagrama em Mermaid.
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic_graph import GraphBuilder

from agent_api.tutor.nodes.alphabet import Alphabet
from agent_api.tutor.nodes.cancel import Cancel
from agent_api.tutor.nodes.conversation import Correct
from agent_api.tutor.nodes.exam import Exam
from agent_api.tutor.nodes.mission import Mission
from agent_api.tutor.nodes.onboarding import Onboarding
from agent_api.tutor.nodes.quiz import Quiz
from agent_api.tutor.nodes.review import Review
from agent_api.tutor.state import Outcome, TutorContext, TutorDeps, TutorNode, TutorState


@dataclass
class Route(TutorNode):
    """Roteamento determinístico: barato, previsível e testável sem LLM."""

    async def run(
        self, ctx: TutorContext
    ) -> Onboarding | Correct | Review | Quiz | Exam | Mission | Alphabet | Cancel:
        state = ctx.state

        if not state.learner.onboarded:
            return Onboarding()

        # Comandos têm prioridade sobre um modo pendente (e o descartam).
        match state.command:
            case "review":
                return Review()
            case "quiz":
                return Quiz()
            case "exam":
                return Exam()
            case "mission":
                return Mission()
            case "alphabet":
                return Alphabet()
            case "cancel":
                return Cancel()

        # Sem comando: a mensagem é a resposta do modo de prática pendente, se houver.
        if state.pending.exam is not None:
            return Exam()

        if state.pending.quiz is not None:
            return Quiz()

        if state.pending.card_id is not None:
            return Review()

        return Correct()


_builder = GraphBuilder(
    name="tutor",
    state_type=TutorState,
    deps_type=TutorDeps,
    input_type=Route,
    output_type=Outcome,
)

_builder.add(_builder.edge_from(_builder.start_node).to(Route))
_builder.add_reachable(Route)

tutor_graph = _builder.build()
