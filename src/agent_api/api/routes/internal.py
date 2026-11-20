import logging

import httpx
from fastapi import APIRouter, Depends

from agent_api.api.deps import HttpDep, RepositoryDep, TurnDepsDep, require_internal_key
from agent_api.api.turn import run_turn
from agent_api.config import get_settings
from agent_api.schemas.conversation import DispatchResult, OutboundMessage

logger = logging.getLogger("agent_api.dispatch")

router = APIRouter(tags=["internal"], dependencies=[Depends(require_internal_key)])


@router.post("/missions/dispatch")
async def dispatch_missions(
    deps: TurnDepsDep, repository: RepositoryDep, http: HttpDep
) -> DispatchResult:
    """Chamado pelo cron. O envio é do gateway, que aplica a allowlist."""
    settings = get_settings()
    sent = failed = 0
    for user_id in await repository.list_ready_user_ids():
        try:
            reply = await run_turn(user_id, "/missao", deps)
            response = await http.post(
                f"{settings.gateway_url}/outbound",
                headers={"X-Internal-Key": settings.internal_api_key.get_secret_value()},
                json=OutboundMessage(user_id=user_id, reply=reply).model_dump(),
                timeout=30,
            )
            response.raise_for_status()
            sent += 1
        except (httpx.HTTPError, ValueError):
            logger.exception("mission dispatch failed")  # sem user_id no log
            failed += 1
    return DispatchResult(sent=sent, failed=failed)
