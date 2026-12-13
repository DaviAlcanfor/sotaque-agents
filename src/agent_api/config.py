from functools import lru_cache
from typing import Final

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AI_GATEWAY_DEFAULT_URL: Final = "https://ai-gateway.vercel.sh/v1"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ai_gateway_api_key: SecretStr
    ai_gateway_base_url: str = AI_GATEWAY_DEFAULT_URL

    model_conversation: str = "openai/gpt-6-luna"
    model_structured: str = "anthropic/claude-haiku-5.5"
    model_stt: str = "openai/gpt-transcribe"
    model_tts: str = "openai/tts-1"
    tts_voice: str = "alloy"

    # Modo ao vivo: OpenAI Realtime direto (o AI Gateway só expõe realtime pelo SDK em TS).
    openai_api_key: SecretStr | None = None  # sem chave, o modo ao vivo responde 503
    model_realtime: str = "gpt-realtime-2.1"
    model_realtime_transcribe: str = "gpt-4o-mini-transcribe"
    realtime_voice: str = "marin"

    # Preço por 1M de tokens, só para estimar custo nos logs (US$).
    price_in_per_mtok: float = 0.10
    price_out_per_mtok: float = 0.50

    database_url: SecretStr  # postgresql://... (Neon/Supabase)
    internal_api_key: SecretStr  # compartilhada com o gateway
    gateway_url: str = ""  # base URL do whatsapp-gateway, usada pelo dispatch de missões
    core_api_url: str = ""  # sotaque-core-api, recebe os eventos do BI; vazio = não manda

    @field_validator("*", mode="before")
    @classmethod
    def strip_whitespace(cls, value: object) -> object:
        """Variável colada no painel costuma vir com quebra de linha, que quebra o header HTTP."""
        return value.strip() if isinstance(value, str) else value


@lru_cache
def get_settings() -> Settings:
    return Settings()
