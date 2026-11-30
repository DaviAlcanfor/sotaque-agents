from dataclasses import dataclass, field
from typing import Final, Literal

from openai import AsyncOpenAI
from pydantic_ai import Agent
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    UserPromptPart,
)
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.settings import ModelSettings
from pydantic_ai.usage import RunUsage

from agent_api.config import get_settings
from agent_api.domain.pending import ChatLine

ModelRole = Literal["conversation", "structured"]

REQUEST_TIMEOUT_S: Final = 30
MAX_RETRIES: Final = 2
_TEMPERATURE_BY_ROLE: Final[dict[ModelRole, float]] = {
    "conversation": 0.7,
    "structured": 0.0,
}


@dataclass(frozen=True, slots=True)
class LlmCall:
    """O que uma chamada de LLM precisa além do agente: papel, entrada e contexto."""

    role: ModelRole
    prompt: str
    instructions: str | None = None
    history: list[ChatLine] = field(default_factory=list)


def build_model(role: ModelRole) -> OpenAIChatModel:
    """Único ponto de criação de modelo. Usa o endpoint compatível com OpenAI do AI Gateway."""
    settings = get_settings()
    model = settings.model_conversation if role == "conversation" else settings.model_structured
    client = AsyncOpenAI(
        base_url=settings.ai_gateway_base_url,
        api_key=settings.ai_gateway_api_key.get_secret_value(),
        timeout=REQUEST_TIMEOUT_S,
        max_retries=MAX_RETRIES,
    )
    return OpenAIChatModel(model, provider=OpenAIProvider(openai_client=client))


def _history(lines: list[ChatLine]) -> list[ModelMessage]:
    return [
        ModelRequest(parts=[UserPromptPart(line.text)])
        if line.role == "user"
        else ModelResponse(parts=[TextPart(line.text)])
        for line in lines
    ]


async def run_agent[T](agent: Agent[None, T], call: LlmCall, usage: RunUsage) -> T:
    """Toda chamada de LLM passa por aqui; `usage` acumula os tokens da rodada."""
    result = await agent.run(
        call.prompt,
        model=build_model(call.role),
        model_settings=ModelSettings(temperature=_TEMPERATURE_BY_ROLE[call.role]),
        instructions=call.instructions,
        message_history=_history(call.history),
        usage=usage,
    )
    return result.output
