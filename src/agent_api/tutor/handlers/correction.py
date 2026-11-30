from pydantic_ai import Agent

from agent_api.domain.models import CorrectionResult
from agent_api.domain.srs import cards_from_mistakes
from agent_api.llm.factory import LlmCall, run_agent
from agent_api.prompts.correction import build_correction_prompt
from agent_api.tutor.turn import Turn

correction_agent = Agent(output_type=CorrectionResult, name="correction")


async def correct(turn: Turn) -> CorrectionResult:
    """Corrige a mensagem (sem histórico) e transforma os erros em cartões de revisão."""
    call = LlmCall("structured", turn.text, instructions=build_correction_prompt(turn.learner))
    result = await run_agent(correction_agent, call, turn.usage)
    if result.has_mistakes:
        await turn.repository.add_cards(
            cards_from_mistakes(turn.learner, result.mistakes, turn.now)
        )
    return result
