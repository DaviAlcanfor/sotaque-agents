from typing import Final, Literal

from langchain_openai import ChatOpenAI

from agent_api.config import get_settings

ModelRole = Literal["conversation", "structured"]

REQUEST_TIMEOUT_S: Final = 30
MAX_RETRIES: Final = 2
_TEMPERATURE_BY_ROLE: Final[dict[ModelRole, float]] = {
    "conversation": 0.7,
    "structured": 0.0,
}


def build_chat_model(role: ModelRole) -> ChatOpenAI:
    """Único ponto de criação de LLM. Usa o endpoint compatível com OpenAI do AI Gateway."""
    settings = get_settings()
    model = settings.model_conversation if role == "conversation" else settings.model_structured
    return ChatOpenAI(
        model=model,
        api_key=settings.ai_gateway_api_key,
        base_url=settings.ai_gateway_base_url,
        temperature=_TEMPERATURE_BY_ROLE[role],
        timeout=REQUEST_TIMEOUT_S,
        max_retries=MAX_RETRIES,
    )
