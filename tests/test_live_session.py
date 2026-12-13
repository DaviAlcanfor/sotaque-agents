import json
from collections.abc import Iterator

import httpx
import pytest
import respx

from agent_api.audio.realtime import CLIENT_SECRETS_URL
from agent_api.config import get_settings

HEADERS = {"X-Internal-Key": "internal-test"}
BODY = {"language": "fr", "level": "A2", "learner_name": "Davi", "safety_id": "ab12cd34"}


@pytest.fixture
def openai_key(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@respx.mock
async def test_live_session_returns_only_the_ephemeral_secret(
    client: httpx.AsyncClient, openai_key: None
) -> None:
    route = respx.post(CLIENT_SECRETS_URL).respond(
        json={"value": "ek_123", "expires_at": 1767000000, "session": {"id": "sess_1"}}
    )

    response = await client.post("/v1/tutor/live-sessions", headers=HEADERS, json=BODY)

    assert response.status_code == 200
    assert response.json() == {
        "client_secret": "ek_123",
        "expires_at": 1767000000,
        "url": "wss://api.openai.com/v1/realtime?model=gpt-realtime-2.1",
    }
    request = route.calls.last.request
    assert request.headers["authorization"] == "Bearer sk-test"
    assert request.headers["openai-safety-identifier"] == "ab12cd34"
    session = json.loads(request.content)["session"]
    assert "Camille" in session["instructions"]  # tutora de francês, vinda do live.yaml
    assert "French" in session["instructions"] and "{{" not in session["instructions"]
    assert session["audio"]["input"]["transcription"]["language"] == "fr"


async def test_live_session_without_openai_key_is_503(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    get_settings.cache_clear()

    response = await client.post("/v1/tutor/live-sessions", headers=HEADERS, json=BODY)

    assert response.status_code == 503


@respx.mock
async def test_live_session_when_openai_fails_is_503(
    client: httpx.AsyncClient, openai_key: None
) -> None:
    respx.post(CLIENT_SECRETS_URL).respond(status_code=500)

    response = await client.post("/v1/tutor/live-sessions", headers=HEADERS, json=BODY)

    assert response.status_code == 503


@respx.mock
async def test_live_session_brings_the_learner_interests(
    client: httpx.AsyncClient, openai_key: None
) -> None:
    route = respx.post(CLIENT_SECRETS_URL).respond(
        json={"value": "ek_1", "expires_at": 1767000000, "session": {}}
    )

    await client.post(
        "/v1/tutor/live-sessions", headers=HEADERS, json={**BODY, "interests": ["music", "travel"]}
    )

    instructions = json.loads(route.calls.last.request.content)["session"]["instructions"]
    assert "music, travel" in instructions


async def test_unknown_interest_is_refused(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/v1/tutor/live-sessions", headers=HEADERS, json={**BODY, "interests": ["astrologia"]}
    )

    assert response.status_code == 422
