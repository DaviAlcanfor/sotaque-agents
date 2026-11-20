from typing import Final, Protocol

import httpx

from agent_api.config import get_settings
from agent_api.domain.languages import LANGUAGES, Language

MAX_AUDIO_BYTES: Final = 10 * 1024 * 1024
STT_TIMEOUT_S: Final = 60


class AudioTooLargeError(ValueError):
    pass


class SpeechToText(Protocol):
    async def transcribe(self, audio: bytes, filename: str, language: Language) -> str: ...


class GatewayWhisper:
    """STT pelo AI Gateway (formato /audio/transcriptions compatível com OpenAI)."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def transcribe(self, audio: bytes, filename: str, language: Language) -> str:
        if len(audio) > MAX_AUDIO_BYTES:
            raise AudioTooLargeError("Áudio grande demais")
        settings = get_settings()
        response = await self._client.post(
            f"{settings.ai_gateway_base_url}/audio/transcriptions",
            headers={"Authorization": f"Bearer {settings.ai_gateway_api_key.get_secret_value()}"},
            data={"model": settings.model_stt, "language": LANGUAGES[language].stt_code},
            files={"file": (filename, audio)},
            timeout=STT_TIMEOUT_S,
        )
        response.raise_for_status()
        return str(response.json()["text"]).strip()
