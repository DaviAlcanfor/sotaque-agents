from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.usage import RunUsage

from agent_api.domain.models import ReviewCard
from agent_api.llm.factory import LlmCall, run_agent
from agent_api.prompts.memory import build_mnemonic_prompt


class Mnemonic(BaseModel):
    tip_pt: str = Field(description="Macete em português, no máximo 2 frases curtas")


mnemonic_agent = Agent(output_type=Mnemonic, name="mnemonic")


async def leech_tip(card: ReviewCard, usage: RunUsage) -> str:
    """Macete de palavra-chave para um cartão teimoso (ver docs/decisions/0006)."""
    call = LlmCall("structured", build_mnemonic_prompt(card))
    return f"🧠 Macete: {(await run_agent(mnemonic_agent, call, usage)).tip_pt}"
