from __future__ import annotations

from dataclasses import dataclass
from typing import Final, get_args

from pydantic_graph import End

from agent_api.domain.exams import DEFAULT_SECTION, EXAMS, SECTION_ALIASES, ExamSection
from agent_api.domain.exams import Exam as ExamSpec
from agent_api.domain.pending import ExamPending, Pending
from agent_api.llm.agents import exam_grade_agent, exam_task_agent
from agent_api.llm.outputs import ExamFeedback, ExamTask
from agent_api.prompts.context import PromptContext
from agent_api.tutor.state import Outcome, TutorContext, TutorNode, TutorState

NO_EXAM: Final = "Primeiro escolha uma prova com /prova (ex.: /prova delf)."
CHOOSE_SECTION: Final = "Escolha: /simulado escrita, fala, leitura ou vocabulario."
DISCLAIMER: Final = "Prática no estilo da prova; a nota é uma estimativa, não oficial."
SECTION_NAMES: Final[dict[ExamSection, str]] = {
    "writing": "escrita",
    "speaking": "fala (responda com um áudio)",
    "reading": "leitura",
    "vocabulary": "vocabulário e gramática",
}


def _exam_context(state: TutorState, exam: ExamSpec, section: ExamSection) -> PromptContext:
    return state.context().model_copy(
        update={
            "exam_name": exam.name,
            "exam_style": exam.style_hint,
            "section": section,
            f"section_{section}": True,
        }
    )


def _format_task(task: ExamTask) -> str:
    questions = "\n".join(f"{i}. {q}" for i, q in enumerate(task.questions, 1))

    return "\n\n".join(part for part in (task.material, questions) if part)


def _format_feedback(feedback: ExamFeedback) -> str:
    total = feedback.task_fulfilment + feedback.coherence + feedback.vocabulary + feedback.grammar
    lines = [
        f"📝 *Feedback* ({DISCLAIMER})",
        f"Tarefa {feedback.task_fulfilment}/5 · Coerência {feedback.coherence}/5 · "
        f"Vocabulário {feedback.vocabulary}/5 · Gramática {feedback.grammar}/5 → *{total}/20*",
    ]

    if feedback.strengths_pt:
        lines.append("✅ " + "\n✅ ".join(feedback.strengths_pt))
    if feedback.improvements_pt:
        lines.append("🔧 " + "\n🔧 ".join(feedback.improvements_pt))

    lines.append(f"💡 Versão melhorada:\n{feedback.improved_version}")

    return "\n\n".join(lines)


@dataclass
class Exam(TutorNode):
    """/simulado: gera uma tarefa no estilo da prova e corrige a próxima mensagem."""

    async def run(self, ctx: TutorContext) -> End[Outcome]:
        state = ctx.state
        exam = EXAMS.get(state.learner.exam) if state.learner.exam else None
        pending = state.pending.exam

        if exam is None:
            return End(Outcome(reply=NO_EXAM))

        if pending is not None and state.command != "exam":  # a mensagem é a resposta
            return End(await _grade(state, exam, pending))

        argument = state.command_arg.strip().lower()
        section = SECTION_ALIASES.get(argument) if argument else DEFAULT_SECTION
        if section is None:
            return End(Outcome(reply=CHOOSE_SECTION))

        return End(await _new_task(state, exam, section))


async def _grade(state: TutorState, exam: ExamSpec, pending: ExamPending) -> Outcome:
    section: ExamSection = pending.section  # type: ignore[assignment]  # só gravamos seções válidas
    context = _exam_context(state, exam, section).model_copy(update={"exam_task": pending.task})

    result = await exam_grade_agent.run(state.text, deps=context, usage=state.usage)

    return Outcome(reply=_format_feedback(result.output))


async def _new_task(state: TutorState, exam: ExamSpec, section: ExamSection) -> Outcome:
    assert section in get_args(ExamSection)

    result = await exam_task_agent.run(deps=_exam_context(state, exam, section), usage=state.usage)
    task = result.output
    shown = _format_task(task)

    text = (
        f"📝 *{exam.name} · {SECTION_NAMES[section]}*\n"
        f"{task.instructions_pt}\n\n"
        f"{shown}\n\n"
        "(/sair para cancelar)"
    )

    return Outcome(reply=text, pending=Pending(exam=ExamPending(section=section, task=shown)))
