from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from agent_api.api.routes import conversations, health, internal, learners
from agent_api.config import get_settings
from agent_api.db.engine import build_engine, build_sessionmaker
from agent_api.db.repository import SqlLearnerRepository
from agent_api.graph.builder import build_graph


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    database_url = settings.database_url.get_secret_value()
    engine = build_engine(database_url)
    async with (
        AsyncPostgresSaver.from_conn_string(database_url) as saver,
        httpx.AsyncClient() as http,
    ):
        await saver.setup()
        app.state.graph = build_graph(saver)
        app.state.repository = SqlLearnerRepository(build_sessionmaker(engine))
        app.state.http = http
        yield
    await engine.dispose()


app = FastAPI(title="Idioma em Contexto — Agent API", version="0.1.0", lifespan=lifespan)
app.include_router(health.router)
app.include_router(conversations.router, prefix="/v1")
app.include_router(learners.router, prefix="/v1")
app.include_router(internal.router, prefix="/internal")
