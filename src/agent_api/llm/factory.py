from functools import cache
from pathlib import Path
from typing import Final, Literal, cast

from pydantic_ai import Agent
from pydantic_ai.agent.spec import AgentSpec
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    UserPromptPart,
)
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.vercel import VercelProvider
from pydantic_ai.template import TemplateStr

from agent_api.config import get_settings
from agent_api.domain.pending import ChatLine
from agent_api.prompts.context import PromptContext

ModelRole = Literal["conversation", "structured"]

PROMPTS_DIR: Final = Path(__file__).parents[1] / "prompts"


def build_model(role: ModelRole) -> OpenAIChatModel:
    """Único ponto de criação de modelo: o AI Gateway da Vercel, com o nome vindo de Settings."""
    settings = get_settings()

    name = settings.model_conversation if role == "conversation" else settings.model_structured
    provider = VercelProvider(
        api_key=settings.ai_gateway_api_key.get_secret_value(),
        base_url=settings.ai_gateway_base_url,
    )

    return OpenAIChatModel(name, provider=provider)


@cache
def load_spec(name: str) -> AgentSpec:
    """Lê `prompts/<name>.yaml` (instruções, `model_settings`, capabilities e metadados)."""
    return AgentSpec.from_file(PROMPTS_DIR / f"{name}.yaml")


def prompt_version(name: str) -> str:
    return str((load_spec(name).metadata or {})["version"])


def render_instructions(name: str, context: PromptContext) -> str:
    """Instruções de um YAML já preenchidas, para quem não é agente do Pydantic AI (o ao vivo)."""
    return TemplateStr(str(load_spec(name).instructions), deps_type=PromptContext).render(context)


def load_agent[OutputT](name: str, output_type: type[OutputT]) -> Agent[PromptContext, OutputT]:
    """Agente definido em YAML. O modelo sai do papel declarado em `metadata.role`."""
    spec = load_spec(name)
    role = cast(ModelRole, (spec.metadata or {})["role"])

    return Agent.from_spec(
        spec,
        model=build_model(role),
        deps_type=PromptContext,
        output_type=output_type,
    )


def to_model_messages(lines: list[ChatLine]) -> list[ModelMessage]:
    """Histórico salvo (texto puro) no formato de mensagens do Pydantic AI."""
    return [
        ModelRequest(parts=[UserPromptPart(line.text)])
        if line.role == "user"
        else ModelResponse(parts=[TextPart(line.text)])
        for line in lines
    ]
