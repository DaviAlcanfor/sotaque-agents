# 0002 · agent-api separado do gateway

**Decisão:** dois serviços FastAPI. O agent-api é agnóstico de canal; o gateway só traduz formatos.
**Motivo:** Telegram, Discord ou um app entram depois como outro gateway, sem mexer no núcleo pedagógico.
**Custo:** o contrato de resposta existe em dois lugares (`schemas/conversation.py` e `agent_client.py`); mudanças de contrato vão nos dois no mesmo PR.
