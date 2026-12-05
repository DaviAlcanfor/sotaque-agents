"""Todos os agentes do projeto, cada um definido em `prompts/<nome>.yaml`."""

from typing import Any, Final

from pydantic_ai import Agent

from agent_api.domain.models import CorrectionResult, Mission
from agent_api.llm.factory import load_agent
from agent_api.llm.outputs import (
    ExamFeedback,
    ExamTask,
    Mnemonic,
    OnboardingStep,
    Translation,
    Verdict,
)
from agent_api.prompts.context import PromptContext

onboarding_agent = load_agent("onboarding", OnboardingStep)
correction_agent = load_agent("correction", CorrectionResult)
tutor_agent = load_agent("tutor", str)

mission_agent = load_agent("mission", Mission)
review_agent = load_agent("review", Verdict)
mnemonic_agent = load_agent("mnemonic", Mnemonic)
translation_agent = load_agent("translation", Translation)

exam_task_agent = load_agent("exam_task", ExamTask)
exam_grade_agent = load_agent("exam_grade", ExamFeedback)

creators_agent = load_agent("creators", str)


# Any: cada agente tem um tipo de saída diferente; a lista só serve para os testes trocarem
# o modelo de todos de uma vez (`agent.override`).
ALL_AGENTS: Final[tuple[Agent[PromptContext, Any], ...]] = (
    onboarding_agent,
    correction_agent,
    tutor_agent,
    mission_agent,
    review_agent,
    mnemonic_agent,
    translation_agent,
    exam_task_agent,
    exam_grade_agent,
    creators_agent,
)
