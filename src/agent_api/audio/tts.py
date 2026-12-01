from typing import Final, Protocol

import httpx

from agent_api.audio.gateway import gateway_headers, gateway_url
from agent_api.config import get_settings

TTS_TIMEOUT_S: Final = 60
VOICE_NOTE_FORMAT: Final = "opus"  # o gateway devolve OGG/Opus, formato de nota de voz do WhatsApp


class TextToSpeech(Protocol):
    async def synthesize_ogg_b64(self, text: str) -> str: ...


class GatewayTts:
    """Fala pelo AI Gateway (rota `/v4/ai/speech-model`); a resposta já vem em base64."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def synthesize_ogg_b64(self, text: str) -> str:
        settings = get_settings()
        response = await self._client.post(
            gateway_url("speech"),
            headers=gateway_headers("speech", settings.model_tts),
            json={"text": text, "voice": settings.tts_voice, "outputFormat": VOICE_NOTE_FORMAT},
            timeout=TTS_TIMEOUT_S,
        )
        response.raise_for_status()

        return str(response.json()["audio"])
