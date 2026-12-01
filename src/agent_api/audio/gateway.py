from typing import Final, Literal

from agent_api.config import get_settings

# O AI Gateway não expõe /audio/speech nem /audio/transcriptions (404). Fala e transcrição usam
# rotas próprias, com JSON e áudio em base64 (https://vercel.com/docs/ai-gateway/modalities).
GATEWAY_ROOT: Final = "https://ai-gateway.vercel.sh/v4/ai"
PROTOCOL_VERSION: Final = "0.0.1"
MODEL_SPEC_VERSION: Final = "4"

Kind = Literal["speech", "transcription"]


def gateway_url(kind: Kind) -> str:
    return f"{GATEWAY_ROOT}/{kind}-model"


def gateway_headers(kind: Kind, model: str) -> dict[str, str]:
    api_key = get_settings().ai_gateway_api_key.get_secret_value()

    return {
        "Authorization": f"Bearer {api_key}",
        "ai-gateway-protocol-version": PROTOCOL_VERSION,
        f"ai-{kind}-model-specification-version": MODEL_SPEC_VERSION,
        "ai-model-id": model,
        "Content-Type": "application/json",
    }
