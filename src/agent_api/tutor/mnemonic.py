from agent_api.domain.models import ReviewCard
from agent_api.llm.agents import mnemonic_agent
from agent_api.tutor.state import TutorState


async def leech_tip(card: ReviewCard, state: TutorState) -> str:
    """Macete de palavra-chave para um cartão teimoso (ver docs/decisions/0006)."""
    context = state.context().model_copy(update={"card_front": card.front, "card_back": card.back})

    result = await mnemonic_agent.run(deps=context, usage=state.usage)

    return f"🧠 Macete: {result.output.tip_pt}"
