import httpx
from pydantic import BaseModel

from agent_api.domain.models import CorrectionResult, Mistake

HEADERS = {"X-Internal-Key": "internal-test"}
Script = dict[type[BaseModel], BaseModel]

PASSE = Mistake(
    original="je vais",
    corrected="je suis allé",
    category="grammar",
    explanation_pt="Passado pede passé composé.",
)


async def test_turn_returns_reply_and_corrections(
    client: httpx.AsyncClient, llm_script: Script
) -> None:
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=True, mistakes=[PASSE])

    response = await client.post(
        "/v1/tutor/turns",
        headers=HEADERS,
        json={
            "language": "fr",
            "level": "A2",
            "history": [{"role": "assistant", "text": "Qu'est-ce que tu as fait ?"}],
            "text": "Samedi je vais au cinéma.",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "Nice! What did you do there?"
    assert body["corrections"][0]["corrected"] == "je suis allé"


async def test_turn_requires_internal_key(client: httpx.AsyncClient) -> None:
    response = await client.post("/v1/tutor/turns", json={"language": "fr", "text": "salut"})

    assert response.status_code == 422  # header obrigatório ausente


async def test_turn_rejects_unknown_language(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/v1/tutor/turns", headers=HEADERS, json={"language": "de", "text": "hallo"}
    )

    assert response.status_code == 422
