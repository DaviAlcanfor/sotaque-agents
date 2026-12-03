from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from agent_api import observability
from agent_api.api.routes import conversations, health, internal, learners, tutor
from agent_api.config import get_settings
from agent_api.db.engine import build_engine, build_sessionmaker
from agent_api.db.repository import SqlLearnerRepository


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    database_url = settings.database_url.get_secret_value()
    engine = build_engine(database_url)
    async with httpx.AsyncClient() as http:
        app.state.repository = SqlLearnerRepository(build_sessionmaker(engine))
        app.state.http = http
        yield
    await engine.dispose()


app = FastAPI(title="Idioma em Contexto — Agent API", version="0.1.0", lifespan=lifespan)
app.include_router(health.router)
app.include_router(conversations.router, prefix="/v1")
app.include_router(learners.router, prefix="/v1")
app.include_router(tutor.router, prefix="/v1")
app.include_router(internal.router, prefix="/internal")
observability.setup(app)
