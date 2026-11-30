from pydantic_ai import Agent

from agent_api.llm.factory import LlmCall, run_agent
from agent_api.prompts.tutor import build_tutor_prompt
from agent_api.tutor.handlers.correction import correct
from agent_api.tutor.turn import Outcome, Turn

tutor_agent = Agent(output_type=str, name="tutor")


async def handle_conversation(turn: Turn) -> Outcome:
    correction = await correct(turn)
    call = LlmCall(
        "conversation",
        turn.text,
        instructions=build_tutor_prompt(turn.learner, correction),
        history=turn.history,
    )
    return Outcome(reply=await run_agent(tutor_agent, call, turn.usage), correction=correction)
