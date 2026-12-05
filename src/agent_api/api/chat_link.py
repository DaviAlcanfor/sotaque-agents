"""`/conectar 123456`: liga este chat à conta do app (o código aparece no Perfil do app).

O core-api confere o código e copia os idiomas e cartões do aluno; aqui nada muda.
"""

import logging
import re
from typing import Final

import httpx

from agent_api.api.deps import TurnDeps
from agent_api.config import get_settings
from agent_api.schemas.conversation import AgentReply

logger = logging.getLogger("agent_api.chat_link")

LINK_TIMEOUT_S: Final = 15
_CODE: Final = re.compile(r"\d{6}")

USAGE: Final = (
    "Para ligar ao app: abra o Sotaque no celular, vá em Perfil → Conectar WhatsApp e mande "
    "aqui /conectar com o código de 6 dígitos."
)
REFUSED: Final = {
    404: "Esse código não vale (ou já venceu). Gere outro no app e mande de novo.",
    409: "Este chat já está ligado a uma conta do app.",
    429: "Tentativas demais. Espere uma hora e tente de novo.",
}


def is_connect(text: str) -> bool:
    return text.strip().lower().partition(" ")[0] == "/conectar"


async def connect(user_id: str, text: str, deps: TurnDeps) -> AgentReply:
    code = text.strip().partition(" ")[2].strip()
    if not _CODE.fullmatch(code):
        return AgentReply(text=USAGE)

    settings = get_settings()
    if not settings.core_api_url:
        return AgentReply(text="Ligar ao app ainda não está disponível.")

    profiles = await deps.repository.list_profiles(user_id)
    cards = [c for p in profiles for c in await deps.repository.list_cards(user_id, p.language)]
    body = {
        "code": code,
        "chat_user_id": user_id,
        "name": next((p.display_name for p in profiles if p.display_name), ""),
        "learners": [{"language": p.language.value, "level": p.level.value} for p in profiles],
        "cards": [
            {
                "language": c.language.value,
                "front": c.front[:200],
                "back": c.back[:200],
                "symbol": c.symbol,
                "box": c.box,
                "lapses": c.lapses,
                "due_at": c.due_at.isoformat(),
            }
            for c in cards
        ],
    }
    try:
        response = await deps.http.post(
            f"{settings.core_api_url}/api/v1/internal/chat-links",
            headers={"X-Internal-Key": settings.internal_api_key.get_secret_value()},
            json=body,
            timeout=LINK_TIMEOUT_S,
        )
    except httpx.HTTPError:
        logger.warning("chat link: core-api fora")  # sem user_id nem código no log
        return AgentReply(text="Não consegui falar com o app agora. Tente de novo daqui a pouco.")

    if response.status_code in REFUSED:
        return AgentReply(text=REFUSED[response.status_code])
    if response.is_error:
        logger.warning("chat link: core-api respondeu %d", response.status_code)
        return AgentReply(text="Não consegui falar com o app agora. Tente de novo daqui a pouco.")

    imported = response.json().get("cards_imported", 0)
    return AgentReply(
        text=f"✅ Pronto! Este chat está ligado ao app. {imported} cartão(ões) foram para lá; "
        "os idiomas também."
    )
