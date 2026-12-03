"""Logfire: traces e logs de todos os serviços num lugar só.

Só envia com `LOGFIRE_TOKEN` no ambiente (testes e máquina local ficam de fora). A regra do
AGENTS.md vale aqui: nada de conversa, áudio, token ou id do aluno nos spans.
"""

import re
from typing import Final

import logfire
from fastapi import FastAPI, Request, WebSocket
from opentelemetry.trace import Span

# Telefone (WhatsApp) e chatId (Telegram) aparecem no caminho das rotas (`/conversations/{user_id}`).
LEARNER_ID_PATTERN: Final = r"\d{8,}"
MASK: Final = "***"
# O Logfire não passa o scrubbing nestes atributos HTTP (nem na mensagem, que sai deles):
# por isso o id é trocado já no início do span.
URL_ATTRIBUTES: Final = ("http.target", "http.url", "url.path", "url.full")


def mask_learner_id(text: str) -> str:
    return re.sub(LEARNER_ID_PATTERN, MASK, text)


def mask_request_url(span: Span, _scope: dict[str, object]) -> None:
    attributes = getattr(span, "attributes", None) or {}
    for key in URL_ATTRIBUTES:
        value = attributes.get(key)
        if isinstance(value, str):
            span.set_attribute(key, mask_learner_id(value))


def request_attributes(
    _request: Request | WebSocket,
    attributes: dict[str, list[dict[str, object]]],  # "values" e "errors" do Logfire
) -> dict[str, object]:
    """Os argumentos da rota têm o texto do aluno: só vai onde a validação falhou, sem o valor."""
    errors = [{"loc": e.get("loc"), "type": e.get("type")} for e in attributes.get("errors", [])]
    return {"errors": errors} if errors else {}


def setup(app: FastAPI) -> None:
    logfire.configure(
        service_name="sotaque-agents",
        send_to_logfire="if-token-present",
        console=False,
        scrubbing=logfire.ScrubbingOptions(extra_patterns=[LEARNER_ID_PATTERN]),
    )
    logfire.instrument_pydantic_ai(include_content=False)  # tempo, tokens e custo; sem conversa
    logfire.instrument_fastapi(
        app, request_attributes_mapper=request_attributes, server_request_hook=mask_request_url
    )
    logfire.instrument_httpx()
