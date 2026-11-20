from typing import Final, get_args

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from agent_api.domain.exams import (
    DEFAULT_SECTION,
    EXAMS,
    SECTION_ALIASES,
    ExamSection,
)
from agent_api.graph.state import CLEAR_PENDING, ExamPending, TutorContext, TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.exam import build_exam_grade_prompt, build_exam_task_prompt

NO_EXAM: Final = "Primeiro escolha uma prova com /prova (ex.: /prova delf)."
SECTION_NAMES: Final = {
    "writing": "escrita",
    "speaking": "fala (responda com um áudio)",
    "reading": "leitura",
    "vocabulary": "vocabulário e gramática",
}
DISCLAIMER: Final = "Prática no estilo da prova; a nota é uma estimativa, não oficial."


class ExamTask(BaseModel):
    instructions_pt: str
    material: str = Field(description="Enunciado, texto ou pergunta, no idioma estudado")
    questions: list[str] = Field(default_factory=list)


class ExamFeedback(BaseModel):
    task_fulfilment: int = Field(ge=0, le=5)
    coherence: int = Field(ge=0, le=5)
    vocabulary: int = Field(ge=0, le=5)
    grammar: int = Field(ge=0, le=5)
    strengths_pt: list[str] = Field(default_factory=list, max_length=3)
    improvements_pt: list[str] = Field(default_factory=list, max_length=3)
    improved_version: str


def _reply(text: str, **extra: object) -> dict[str, object]:
    return {"messages": [AIMessage(text)], "reply": text, **CLEAR_PENDING, **extra}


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


async def exam_node(state: TutorState, runtime: Runtime[TutorContext]) -> dict[str, object]:
    learner = state["learner"]
    exam = EXAMS.get(learner.exam) if learner.exam else None
    pending = state.get("pending_exam")

    if pending is not None and state.get("command") != "exam":  # a mensagem é a resposta
        if exam is None:
            return _reply(NO_EXAM)
        section: ExamSection = pending["section"]  # type: ignore[assignment]  # só gravamos seções válidas
        llm = build_chat_model("structured").with_structured_output(ExamFeedback)
        feedback = await llm.ainvoke(
            [
                SystemMessage(build_exam_grade_prompt(learner, exam, section)),
                HumanMessage(
                    f"Task:\n{pending['task']}\n\nLearner answer:\n{state['messages'][-1].text}"
                ),
            ]
        )
        assert isinstance(feedback, ExamFeedback)
        return _reply(_format_feedback(feedback))

    if exam is None:
        return _reply(NO_EXAM)
    argument = state.get("command_arg", "").strip().lower()
    chosen = SECTION_ALIASES.get(argument) if argument else DEFAULT_SECTION
    if chosen is None:
        return _reply("Escolha: /simulado escrita, fala, leitura ou vocabulario.")

    llm = build_chat_model("structured").with_structured_output(ExamTask)
    task = await llm.ainvoke([SystemMessage(build_exam_task_prompt(learner, exam, chosen))])
    assert isinstance(task, ExamTask)
    assert chosen in get_args(ExamSection)
    shown = _format_task(task)
    text = f"📝 *{exam.name} · {SECTION_NAMES[chosen]}*\n{task.instructions_pt}\n\n{shown}\n\n(/sair para cancelar)"
    return _reply(text, pending_exam=ExamPending(section=chosen, task=shown))
