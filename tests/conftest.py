import os

os.environ.setdefault("AI_GATEWAY_API_KEY", "test-key")
os.environ.setdefault("DATABASE_URL", "postgresql://unused")
os.environ.setdefault("INTERNAL_API_KEY", "internal-test")
os.environ.setdefault("GATEWAY_URL", "https://gateway.test")

from collections.abc import AsyncIterator  # noqa: E402
from typing import Any  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from langchain_core.messages import AIMessage  # noqa: E402
from langgraph.checkpoint.memory import MemorySaver  # noqa: E402
from pydantic import BaseModel  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from agent_api.api import deps  # noqa: E402
from agent_api.db.repository import SqlLearnerRepository  # noqa: E402
from agent_api.db.tables import Base  # noqa: E402
from agent_api.graph.builder import build_graph  # noqa: E402
from agent_api.main import app
from agent_api.search.web import SearchAnswer  # noqa: E402

HEADERS = {"X-Internal-Key": "internal-test"}


class FakeLLM:
    """Substitui o ChatOpenAI: devolve objetos prontos por schema e texto fixo na conversa."""

    def __init__(
        self,
        structured: dict[type[BaseModel], BaseModel],
        text: str,
        schema: type[BaseModel] | None = None,
    ) -> None:
        self._structured = structured
        self._text = text
        self._schema = schema

    def with_structured_output(self, schema: type[BaseModel]) -> "FakeLLM":
        return FakeLLM(self._structured, self._text, schema)

    async def ainvoke(self, _messages: Any) -> Any:
        if self._schema is not None:
            return self._structured[self._schema]
        return AIMessage(self._text)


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

    async def ask(self, system: str, question: str) -> SearchAnswer:
        self.questions.append(question)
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
def llm_script(monkeypatch: pytest.MonkeyPatch) -> dict[type[BaseModel], BaseModel]:
    """Dicionário mutável: cada teste registra a saída estruturada que o 'modelo' devolve."""
    script: dict[type[BaseModel], BaseModel] = {}
    fake = lambda _role: FakeLLM(script, "Nice! What did you do there?")  # noqa: E731
    modules = (
        "onboarding",
        "correction",
        "conversation",
        "mission",
        "review",
        "exam",
        "memory",
    )
    for module in modules:
        monkeypatch.setattr(f"agent_api.graph.nodes.{module}.build_chat_model", fake)
    return script


@pytest.fixture
async def client(
    repo: SqlLearnerRepository, llm_script: dict[type[BaseModel], BaseModel], search: FakeSearch
) -> AsyncIterator[httpx.AsyncClient]:
    api: FastAPI = app
    graph = build_graph(MemorySaver())
    api.dependency_overrides[deps.get_graph] = lambda: graph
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
