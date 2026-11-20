from langchain_core.messages import AIMessage, SystemMessage
from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from agent_api.domain.levels import CefrLevel, Interest
from agent_api.graph.state import TutorContext, TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.onboarding import build_onboarding_prompt


class OnboardingStep(BaseModel):
    reply_pt: str = Field(description="Próxima mensagem para o aluno, em português")
    display_name: str | None = None
    level: CefrLevel | None = None
    interests: list[Interest] = Field(default_factory=list)
    is_complete: bool


async def onboarding_node(state: TutorState, runtime: Runtime[TutorContext]) -> dict[str, object]:
    llm = build_chat_model("structured").with_structured_output(OnboardingStep)
    prompt = SystemMessage(build_onboarding_prompt(state["learner"]))
    step = await llm.ainvoke([prompt, *state["messages"]])
    assert isinstance(step, OnboardingStep)

    learner = state["learner"]
    updated = learner.model_copy(
        update={
            "display_name": step.display_name or learner.display_name,
            "level": step.level or learner.level,
            "interests": step.interests or learner.interests,
            "onboarded": step.is_complete,
        }
    )
    await runtime.context.repository.save_profile(updated)
    return {"learner": updated, "messages": [AIMessage(step.reply_pt)], "reply": step.reply_pt}
