from pydantic import BaseModel, Field

from agent_api.domain.models import ReviewCard
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.memory import build_mnemonic_prompt


class Mnemonic(BaseModel):
    tip_pt: str = Field(description="Macete em português, no máximo 2 frases curtas")


async def leech_tip(card: ReviewCard) -> str:
    """Macete de palavra-chave para um cartão teimoso (ver docs/decisions/0006)."""
    llm = build_chat_model("structured").with_structured_output(Mnemonic)
    mnemonic = await llm.ainvoke([build_mnemonic_prompt(card)])
    assert isinstance(mnemonic, Mnemonic)
    return f"🧠 Macete: {mnemonic.tip_pt}"
