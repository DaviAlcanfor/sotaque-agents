from dataclasses import dataclass
from typing import Final, Protocol

import httpx

from agent_api.config import get_settings

SEARCH_TIMEOUT_S: Final = 60
MAX_SOURCES: Final = 6


@dataclass(frozen=True, slots=True)
class SearchAnswer:
    text: str
    sources: list[str]  # URLs que sustentam a resposta


class WebSearch(Protocol):
    async def ask(self, system: str, question: str) -> SearchAnswer: ...


def _sources(data: dict[str, object]) -> list[str]:
    """Perplexity devolve `citations` (lista de URLs) e/ou `search_results` (lista de objetos)."""
    urls: list[str] = []
    citations = data.get("citations")
    if isinstance(citations, list):
        urls += [c for c in citations if isinstance(c, str)]
    results = data.get("search_results")
    if isinstance(results, list):
        urls += [r["url"] for r in results if isinstance(r, dict) and isinstance(r.get("url"), str)]
    unique = dict.fromkeys(u for u in urls if u.startswith(("http://", "https://")))
    return list(unique)[:MAX_SOURCES]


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
        return SearchAnswer(text=text, sources=_sources(data))
