import base64
import json

import httpx
import pytest
import respx

from agent_api.audio.stt import AudioTooLargeError, GatewayWhisper
from agent_api.audio.tts import GatewayTts
from agent_api.domain.languages import Language

SPEECH = "https://ai-gateway.vercel.sh/v4/ai/speech-model"
TRANSCRIPTION = "https://ai-gateway.vercel.sh/v4/ai/transcription-model"


@respx.mock
async def test_tts_uses_speech_route_and_returns_base64_opus() -> None:
    audio = base64.b64encode(b"OggS-fake").decode()
    route = respx.post(SPEECH).respond(json={"audio": audio, "warnings": []})

    async with httpx.AsyncClient() as http:
        result = await GatewayTts(http).synthesize_ogg_b64("Bonjour")

    assert result == audio  # já vem em base64 do gateway
    request = route.calls.last.request
    assert request.headers["ai-model-id"] == "openai/tts-1"
    assert request.headers["ai-speech-model-specification-version"] == "4"
    assert request.headers["authorization"] == "Bearer test-key"
    assert json.loads(request.content) == {
        "text": "Bonjour",
        "voice": "alloy",
        "outputFormat": "opus",
    }


@respx.mock
async def test_stt_sends_base64_audio_with_media_type_and_language_hint() -> None:
    route = respx.post(TRANSCRIPTION).respond(json={"text": "  Bonjour Camille ", "warnings": []})

    async with httpx.AsyncClient() as http:
        text = await GatewayWhisper(http).transcribe(b"OGGDATA", "voice.oga", Language.FR)

    assert text == "Bonjour Camille"
    request = route.calls.last.request
    assert request.headers["ai-model-id"] == "openai/gpt-transcribe"
    assert request.headers["ai-transcription-model-specification-version"] == "4"
    body = json.loads(request.content)
    assert base64.b64decode(body["audio"]) == b"OGGDATA"
    assert body["mediaType"] == "audio/ogg"
    assert body["providerOptions"] == {"openai": {"languages": ["fr"]}}


@respx.mock
@pytest.mark.parametrize(
    ("filename", "media_type"),
    [("a.mp3", "audio/mpeg"), ("a.wav", "audio/wav"), ("sem-extensao", "audio/ogg")],
)
async def test_stt_media_type_follows_file_extension(filename: str, media_type: str) -> None:
    route = respx.post(TRANSCRIPTION).respond(json={"text": "ok"})

    async with httpx.AsyncClient() as http:
        await GatewayWhisper(http).transcribe(b"x", filename, Language.ZH)

    assert json.loads(route.calls.last.request.content)["mediaType"] == media_type


async def test_stt_rejects_oversized_audio_before_calling_the_gateway() -> None:
    async with httpx.AsyncClient() as http:
        with pytest.raises(AudioTooLargeError):
            await GatewayWhisper(http).transcribe(
                b"x" * (10 * 1024 * 1024 + 1), "a.ogg", Language.FR
            )
