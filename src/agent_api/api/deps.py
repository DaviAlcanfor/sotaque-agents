import secrets
from typing import Annotated

import httpx
from fastapi import Depends, Header, HTTPException, Request, status

from agent_api.audio.stt import GatewayWhisper, SpeechToText
from agent_api.audio.tts import GatewayTts, TextToSpeech
from agent_api.config import get_settings
from agent_api.db.repository import LearnerRepository
from agent_api.graph.builder import TutorGraph
from agent_api.search.web import SonarSearch, WebSearch


async def require_internal_key(x_internal_key: Annotated[str, Header()]) -> None:
    expected = get_settings().internal_api_key.get_secret_value()
    if not secrets.compare_digest(x_internal_key, expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid internal key")


def get_graph(request: Request) -> TutorGraph:
    graph: TutorGraph = request.app.state.graph
    return graph


def get_repository(request: Request) -> LearnerRepository:
    repository: LearnerRepository = request.app.state.repository
    return repository


def get_http(request: Request) -> httpx.AsyncClient:
    http: httpx.AsyncClient = request.app.state.http
    return http


def get_stt(http: Annotated[httpx.AsyncClient, Depends(get_http)]) -> SpeechToText:
    return GatewayWhisper(http)


def get_tts(http: Annotated[httpx.AsyncClient, Depends(get_http)]) -> TextToSpeech:
    return GatewayTts(http)


def get_search(http: Annotated[httpx.AsyncClient, Depends(get_http)]) -> WebSearch:
    return SonarSearch(http)


GraphDep = Annotated[TutorGraph, Depends(get_graph)]
RepositoryDep = Annotated[LearnerRepository, Depends(get_repository)]
HttpDep = Annotated[httpx.AsyncClient, Depends(get_http)]
SttDep = Annotated[SpeechToText, Depends(get_stt)]
TtsDep = Annotated[TextToSpeech, Depends(get_tts)]
SearchDep = Annotated[WebSearch, Depends(get_search)]


class TurnDeps:
    """Agrupa o que uma rodada de conversa precisa (mantém as rotas com poucos parâmetros)."""

    def __init__(
        self, graph: GraphDep, repository: RepositoryDep, tts: TtsDep, search: SearchDep
    ) -> None:
        self.graph = graph
        self.repository = repository
        self.tts = tts
        self.search = search


TurnDepsDep = Annotated[TurnDeps, Depends()]
