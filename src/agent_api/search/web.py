import asyncio
import re
from dataclasses import dataclass
from typing import Final, Protocol

import httpx

from agent_api.config import get_settings

SEARCH_TIMEOUT_S: Final = 60
LINK_CHECK_TIMEOUT_S: Final = 6
MAX_SOURCES: Final = 6
DEAD_STATUSES: Final = {404, 410}
_URL: Final = re.compile(r"https?://[^\s)\[\]>\"']+")  # '[' corta marcadores colados: url[1]
_TRAILING: Final = ".,;:!?*"


@dataclass(frozen=True, slots=True)
class SearchAnswer:
    text: str
    sources: list[str]  # URLs que sustentam a resposta


class WebSearch(Protocol):
    async def ask(self, system: str, question: str) -> SearchAnswer: ...


def _urls_in(text: str) -> list[str]:
    return [url.rstrip(_TRAILING) for url in _URL.findall(text)]


def _sources(data: dict[str, object], text: str) -> list[str]:
    """URLs citadas no texto (o gateway não devolve as fontes do Sonar separadas), mais
    `citations`/`search_results` quando o provedor as enviar."""
    urls = _urls_in(text)
    citations = data.get("citations")
    if isinstance(citations, list):
        urls += [c for c in citations if isinstance(c, str)]
    results = data.get("search_results")
    if isinstance(results, list):
        urls += [r["url"] for r in results if isinstance(r, dict) and isinstance(r.get("url"), str)]
    return list(dict.fromkeys(u for u in urls if u.startswith(("http://", "https://"))))


async def _is_dead(client: httpx.AsyncClient, url: str) -> bool:
    """Só 404/410 contam como link morto; falha de rede ou bloqueio de bot não descarta."""
    try:
        response = await client.get(url, follow_redirects=True, timeout=LINK_CHECK_TIMEOUT_S)
    except httpx.HTTPError:
        return False
    return response.status_code in DEAD_STATUSES


async def _drop_dead_links(client: httpx.AsyncClient, answer: SearchAnswer) -> SearchAnswer:
    dead = {
        url
        for url, is_dead in zip(
            answer.sources,
            await asyncio.gather(*(_is_dead(client, u) for u in answer.sources)),
            strict=True,
        )
        if is_dead
    }
    if not dead:
        return answer
    kept_lines = [line for line in answer.text.splitlines() if not any(u in line for u in dead)]
    return SearchAnswer("\n".join(kept_lines).strip(), [u for u in answer.sources if u not in dead])


class SonarSearch:
    """Busca na web pelo AI Gateway (`perplexity/sonar`): mesma chave e endpoint dos outros modelos."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def ask(self, system: str, question: str) -> SearchAnswer:
        settings = get_settings()
        response = await self._client.post(
            f"{settings.ai_gateway_base_url}/chat/completions",
            headers={"Authorization": f"Bearer {settings.ai_gateway_api_key.get_secret_value()}"},
            json={
                "model": settings.model_search,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": question},
                ],
            },
            timeout=SEARCH_TIMEOUT_S,
        )
        response.raise_for_status()
        data = response.json()
        text = str(data["choices"][0]["message"]["content"]).strip()
        answer = SearchAnswer(text=text, sources=_sources(data, text)[:MAX_SOURCES])
        return await _drop_dead_links(self._client, answer)
