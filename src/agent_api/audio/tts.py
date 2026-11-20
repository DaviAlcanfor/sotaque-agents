import base64
from typing import Final, Protocol

import httpx

from agent_api.config import get_settings

TTS_TIMEOUT_S: Final = 60


class TextToSpeech(Protocol):
    async def synthesize_ogg_b64(self, text: str) -> str: ...


class GatewayTts:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def synthesize_ogg_b64(self, text: str) -> str:
        settings = get_settings()
        response = await self._client.post(
            f"{settings.ai_gateway_base_url}/audio/speech",
            headers={"Authorization": f"Bearer {settings.ai_gateway_api_key.get_secret_value()}"},
            json={
                "model": settings.model_tts,
                "voice": settings.tts_voice,
                "input": text,
                "response_format": "opus",  # OGG/Opus: formato de nota de voz do WhatsApp
            },
            timeout=TTS_TIMEOUT_S,
        )
        response.raise_for_status()
        return base64.b64encode(response.content).decode()
