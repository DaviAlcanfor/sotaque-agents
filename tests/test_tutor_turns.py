import base64

import httpx
from pydantic import BaseModel

from agent_api.api import deps
from agent_api.domain.languages import Language
from agent_api.domain.models import CorrectionResult, Mission, Mistake
from agent_api.llm.outputs import Mnemonic, Translation
from agent_api.main import app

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


async def test_a_live_call_is_corrected_in_one_go(
    client: httpx.AsyncClient, llm_script: Script
) -> None:
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=True, mistakes=[PASSE])

    response = await client.post(
        "/v1/tutor/call-corrections",
        headers=HEADERS,
        json={"language": "fr", "level": "A2", "lines": ["Ça va bien", "Samedi je vais au cinéma"]},
    )

    assert response.status_code == 200
    assert [c["corrected"] for c in response.json()["corrections"]] == ["je suis allé"]


async def test_the_app_gets_a_mission_of_the_day(
    client: httpx.AsyncClient, llm_script: Script
) -> None:
    llm_script[Mission] = Mission(
        title="No café",
        task="Commande un café.",
        hint_pt="Use je voudrais.",
        target_words=["un café"],
    )

    response = await client.post(
        "/v1/tutor/missions",
        headers=HEADERS,
        json={"language": "fr", "level": "A1", "interests": ["travel"]},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "No café"


async def test_a_stubborn_card_gets_a_tip(client: httpx.AsyncClient, llm_script: Script) -> None:
    llm_script[Mnemonic] = Mnemonic(tip_pt='Pense em "sui" de sushi indo a pé.')

    response = await client.post(
        "/v1/tutor/mnemonics",
        headers=HEADERS,
        json={"language": "fr", "card_front": 'Corrija: "je vais"', "card_back": "je suis allé"},
    )

    assert response.status_code == 200
    assert "sushi" in response.json()["tip_pt"]


async def test_a_caption_is_translated_on_request(
    client: httpx.AsyncClient, llm_script: Script
) -> None:
    llm_script[Translation] = Translation(text_pt="Que legal! O que vocês compraram?")

    response = await client.post(
        "/v1/tutor/translations",
        headers=HEADERS,
        json={"language": "fr", "text": "Ah, sympa ! Qu'est-ce que vous avez acheté ?"},
    )

    assert response.status_code == 200
    assert response.json() == {"text_pt": "Que legal! O que vocês compraram?"}


async def test_turn_requires_internal_key(client: httpx.AsyncClient) -> None:
    response = await client.post("/v1/tutor/turns", json={"language": "fr", "text": "salut"})

    assert response.status_code == 422  # header obrigatório ausente


async def test_turn_rejects_unknown_language(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/v1/tutor/turns", headers=HEADERS, json={"language": "de", "text": "hallo"}
    )

    assert response.status_code == 422


class _FakeStt:
    def __init__(self, text: str) -> None:
        self.text = text
        self.got: list[tuple[bytes, str, Language]] = []

    async def transcribe(self, audio: bytes, filename: str, language: Language) -> str:
        self.got.append((audio, filename, language))
        return self.text


async def _transcribe(client: httpx.AsyncClient, stt: _FakeStt, audio_b64: str) -> httpx.Response:
    app.dependency_overrides[deps.get_stt] = lambda: stt
    return await client.post(
        "/v1/tutor/transcriptions",
        headers=HEADERS,
        json={"language": "fr", "filename": "a.m4a", "audio_b64": audio_b64},
    )


async def test_transcription_decodes_and_passes_the_language(client: httpx.AsyncClient) -> None:
    stt = _FakeStt("Bonjour")

    response = await _transcribe(client, stt, base64.b64encode(b"AUDIO").decode())

    assert response.json() == {"transcript": "Bonjour"}
    assert stt.got == [(b"AUDIO", "a.m4a", Language.FR)]


async def test_silence_and_bad_base64_are_422(client: httpx.AsyncClient) -> None:
    assert (await _transcribe(client, _FakeStt(""), "QUJD")).status_code == 422
    assert (await _transcribe(client, _FakeStt("x"), "not base64!")).status_code == 422
