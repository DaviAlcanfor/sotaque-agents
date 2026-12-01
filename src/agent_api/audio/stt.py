import base64
from pathlib import PurePath
from typing import Final, Protocol

import httpx

from agent_api.audio.gateway import gateway_headers, gateway_url
from agent_api.config import get_settings
from agent_api.domain.languages import LANGUAGES, Language

MAX_AUDIO_BYTES: Final = 10 * 1024 * 1024
STT_TIMEOUT_S: Final = 60
DEFAULT_MEDIA_TYPE: Final = "audio/ogg"  # nota de voz do WhatsApp: OGG/Opus
_MEDIA_TYPES: Final = {
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".opus": "audio/ogg",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".wav": "audio/wav",
}


class AudioTooLargeError(ValueError):
    pass


class SpeechToText(Protocol):
    async def transcribe(self, audio: bytes, filename: str, language: Language) -> str: ...


class GatewayWhisper:
    """Transcrição pelo AI Gateway (rota `/v4/ai/transcription-model`, áudio em base64)."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def transcribe(self, audio: bytes, filename: str, language: Language) -> str:
        if len(audio) > MAX_AUDIO_BYTES:
            raise AudioTooLargeError("Áudio grande demais")

        model = get_settings().model_stt
        media_type = _MEDIA_TYPES.get(PurePath(filename).suffix.lower(), DEFAULT_MEDIA_TYPE)
        response = await self._client.post(
            gateway_url("transcription"),
            headers=gateway_headers("transcription", model),
            json={
                "audio": base64.b64encode(audio).decode(),
                "mediaType": media_type,
                # dica de idioma: ajuda a não confundir o sotaque do aluno com outra língua
                "providerOptions": {"openai": {"languages": [LANGUAGES[language].stt_code]}},
            },
            timeout=STT_TIMEOUT_S,
        )
        response.raise_for_status()

        return str(response.json()["text"]).strip()
