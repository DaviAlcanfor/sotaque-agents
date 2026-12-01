import os

os.environ.setdefault("AI_GATEWAY_API_KEY", "test-key")
os.environ.setdefault("DATABASE_URL", "postgresql://unused")
os.environ.setdefault("INTERNAL_API_KEY", "internal-test")
os.environ.setdefault("GATEWAY_URL", "https://gateway.test")
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from collections.abc import AsyncIterator, Iterator  # noqa: E402
from contextlib import ExitStack  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from pydantic import BaseModel  # noqa: E402
from pydantic_ai import Agent, models  # noqa: E402
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart  # noqa: E402
from pydantic_ai.models.function import AgentInfo, FunctionModel  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from agent_api.api import deps  # noqa: E402
from agent_api.db.repository import SqlLearnerRepository  # noqa: E402
from agent_api.db.tables import Base  # noqa: E402
from agent_api.domain.models import LearnerProfile  # noqa: E402
from agent_api.llm.agents import ALL_AGENTS  # noqa: E402
from agent_api.main import app  # noqa: E402
from agent_api.prompts.context import PromptContext  # noqa: E402
from agent_api.search.web import SearchAnswer  # noqa: E402

models.ALLOW_MODEL_REQUESTS = False  # nenhum teste fala com um provedor de verdade

HEADERS = {"X-Internal-Key": "internal-test"}


def fake_model(script: dict[type[BaseModel], BaseModel], text: str) -> FunctionModel:
    """Substitui o modelo real: saída estruturada pronta por schema e texto fixo na conversa."""

    def respond(_messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        if not info.output_tools:
            return ModelResponse(parts=[TextPart(text)])
        tool = info.output_tools[0]
        by_name = {schema.__name__: value for schema, value in script.items()}
        value = by_name[str(tool.parameters_json_schema["title"])]
        return ModelResponse(parts=[ToolCallPart(tool.name, value.model_dump(mode="json"))])

    return FunctionModel(respond)


async def render_instructions(agent: Agent[PromptContext, object], context: PromptContext) -> str:
    """Instruções que o agente mandaria ao modelo (template do YAML já preenchido)."""
    seen: list[str] = []

    def capture(_messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        seen.append(info.instructions or "")
        if info.output_tools:
            return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, {})])
        return ModelResponse(parts=[TextPart("ok")])

    with agent.override(model=FunctionModel(capture)):
        try:
            await agent.run("oi", deps=context)
        except Exception:  # noqa: BLE001  saída vazia pode não validar; só queremos as instruções
            pass
    return seen[0]


class FakeTts:
    async def synthesize_ogg_b64(self, text: str) -> str:
        return "T0dH"  # "OGG" em base64


class FakeSearch:
    """Busca falsa: devolve uma resposta fixa e registra o que foi perguntado."""

    def __init__(self) -> None:
        self.answer = SearchAnswer(
            "1. Canal Exemplo (YouTube): fala claro.", ["https://youtube.com/@x"]
        )
        self.questions: list[str] = []

    async def ask(self, learner: LearnerProfile, request: str) -> SearchAnswer:
        self.questions.append(f"{learner.language.value}:{learner.level.value}:{request}")
        return self.answer


@pytest.fixture
def search() -> FakeSearch:
    return FakeSearch()


@pytest.fixture
async def repo() -> AsyncIterator[SqlLearnerRepository]:
    from agent_api.db.engine import build_sessionmaker

    engine = create_async_engine(
        "sqlite+aiosqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield SqlLearnerRepository(build_sessionmaker(engine))
    await engine.dispose()


@pytest.fixture
def llm_script() -> Iterator[dict[type[BaseModel], BaseModel]]:
    """Dicionário mutável: cada teste registra a saída estruturada que o 'modelo' devolve."""
    script: dict[type[BaseModel], BaseModel] = {}
    model = fake_model(script, "Nice! What did you do there?")

    with ExitStack() as stack:
        for agent in ALL_AGENTS:
            stack.enter_context(agent.override(model=model))
        yield script


@pytest.fixture
async def client(
    repo: SqlLearnerRepository, llm_script: dict[type[BaseModel], BaseModel], search: FakeSearch
) -> AsyncIterator[httpx.AsyncClient]:
    api: FastAPI = app
    api.dependency_overrides[deps.get_repository] = lambda: repo
    api.dependency_overrides[deps.get_tts] = lambda: FakeTts()
    api.dependency_overrides[deps.get_search] = lambda: search
    outbound_http = httpx.AsyncClient()  # chamadas ao gateway são interceptadas com respx
    api.dependency_overrides[deps.get_http] = lambda: outbound_http
    # ASGITransport não roda o lifespan (que exige Postgres) e compartilha o event loop do teste
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=api), base_url="http://t") as c:
        yield c
    await outbound_http.aclose()
    api.dependency_overrides.clear()
