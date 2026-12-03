"""Modo ao vivo: cria uma sessão do OpenAI Realtime e devolve só a chave efêmera.

O app fala direto com a OpenAI (WebSocket) usando essa chave, que expira em minutos e não
dá acesso a mais nada. As instruções saem de `prompts/live.yaml`; a chave de verdade nunca sai
daqui.
"""

from typing import Final

import httpx

from agent_api.config import get_settings
from agent_api.domain.languages import LANGUAGES, Language
from agent_api.llm.factory import render_instructions
from agent_api.prompts.context import PromptContext
from agent_api.schemas.tutor import LiveSession

CLIENT_SECRETS_URL: Final = "https://api.openai.com/v1/realtime/client_secrets"
REALTIME_WS_URL: Final = "wss://api.openai.com/v1/realtime"
# Só para abrir a conexão: a chamada em si pode durar mais que isso.
SECRET_TTL_S: Final = 120
TIMEOUT_S: Final = 15


class RealtimeUnavailableError(RuntimeError):
    pass


async def create_live_session(
    http: httpx.AsyncClient, context: PromptContext, language: Language, safety_id: str
) -> LiveSession:
    settings = get_settings()
    if settings.openai_api_key is None:
        raise RealtimeUnavailableError("OPENAI_API_KEY não configurada")

    session = {
        "type": "realtime",
        "model": settings.model_realtime,
        "instructions": render_instructions("live", context),
        "audio": {
            "input": {
                # A fala do aluno também vira texto, para a legenda na tela.
                "transcription": {
                    "model": settings.model_realtime_transcribe,
                    "language": LANGUAGES[language].stt_code,
                },
            },
            "output": {"voice": settings.realtime_voice},
        },
    }
    try:
        response = await http.post(
            CLIENT_SECRETS_URL,
            headers={
                "Authorization": f"Bearer {settings.openai_api_key.get_secret_value()}",
                # Pseudônimo estável do aluno: a OpenAI usa para detectar abuso por usuário.
                "OpenAI-Safety-Identifier": safety_id,
            },
            json={
                "expires_after": {"anchor": "created_at", "seconds": SECRET_TTL_S},
                "session": session,
            },
            timeout=TIMEOUT_S,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RealtimeUnavailableError("OpenAI Realtime indisponível") from exc

    body = response.json()
    return LiveSession(
        client_secret=body["value"],
        expires_at=body["expires_at"],
        url=f"{REALTIME_WS_URL}?model={settings.model_realtime}",
    )
