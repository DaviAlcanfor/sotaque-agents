import asyncio
import re
from dataclasses import dataclass
from typing import Final, Protocol

import httpx

from agent_api.domain.models import LearnerProfile
from agent_api.llm.agents import creators_agent
from agent_api.prompts.context import prompt_context

LINK_CHECK_TIMEOUT_S: Final = 6
MAX_SOURCES: Final = 6
DEAD_STATUSES: Final = {404, 410}
DEFAULT_TOPIC: Final = "my interests"

_URL: Final = re.compile(r"https?://[^\s)\[\]>\"']+")  # '[' corta marcadores colados: url[1]
_TRAILING: Final = ".,;:!?*"


@dataclass(frozen=True, slots=True)
class SearchAnswer:
    text: str
    sources: list[str]  # URLs que sustentam a resposta


class CreatorSearch(Protocol):
    async def ask(self, learner: LearnerProfile, request: str) -> SearchAnswer: ...


class WebCreatorSearch:
    """Busca criadores com o agente `prompts/creators.yaml` (capability `WebSearch` do
    Pydantic AI) e descarta links que não existem mais."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def ask(self, learner: LearnerProfile, request: str) -> SearchAnswer:
        result = await creators_agent.run(
            request.strip() or DEFAULT_TOPIC, deps=prompt_context(learner)
        )
        text = result.output.strip()

        answer = SearchAnswer(text=text, sources=urls_in(text)[:MAX_SOURCES])

        return await _drop_dead_links(self._client, answer)


def urls_in(text: str) -> list[str]:
    """URLs citadas no texto, sem duplicata e sem a pontuação colada no fim."""
    urls = [url.rstrip(_TRAILING) for url in _URL.findall(text)]

    return list(dict.fromkeys(urls))


async def _is_dead(client: httpx.AsyncClient, url: str) -> bool:
    """Só 404/410 contam como link morto; falha de rede ou bloqueio de bot não descarta."""
    try:
        response = await client.get(url, follow_redirects=True, timeout=LINK_CHECK_TIMEOUT_S)
    except httpx.HTTPError:
        return False

    return response.status_code in DEAD_STATUSES


async def _drop_dead_links(client: httpx.AsyncClient, answer: SearchAnswer) -> SearchAnswer:
    checks = await asyncio.gather(*(_is_dead(client, url) for url in answer.sources))
    dead = {url for url, is_dead in zip(answer.sources, checks, strict=True) if is_dead}

    if not dead:
        return answer

    kept_lines = [line for line in answer.text.splitlines() if not any(u in line for u in dead)]
    kept_sources = [url for url in answer.sources if url not in dead]

    return SearchAnswer("\n".join(kept_lines).strip(), kept_sources)
