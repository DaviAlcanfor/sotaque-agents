from pydantic import BaseModel, Field
from pydantic_ai import Agent

from agent_api.domain.levels import CefrLevel, Interest
from agent_api.llm.factory import LlmCall, run_agent
from agent_api.prompts.onboarding import build_onboarding_prompt
from agent_api.tutor.turn import Outcome, Turn


class OnboardingStep(BaseModel):
    reply_pt: str = Field(description="Próxima mensagem para o aluno, em português")
    display_name: str | None = None
    level: CefrLevel | None = None
    interests: list[Interest] = Field(default_factory=list)
    is_complete: bool


onboarding_agent = Agent(output_type=OnboardingStep, name="onboarding")


async def handle_onboarding(turn: Turn) -> Outcome:
    call = LlmCall(
        "structured",
        turn.text,
        instructions=build_onboarding_prompt(turn.learner),
        history=turn.history,
    )
    step = await run_agent(onboarding_agent, call, turn.usage)

    learner = turn.learner
    updated = learner.model_copy(
        update={
            "display_name": step.display_name or learner.display_name,
            "level": step.level or learner.level,
            "interests": step.interests or learner.interests,
            "onboarded": step.is_complete,
        }
    )
    await turn.repository.save_profile(updated)
    return Outcome(reply=step.reply_pt, pending=turn.pending)
