# Idioma em Contexto

Tutor de inglês (A1–A2) para brasileiros no WhatsApp. Plano completo em [PLAN.md](PLAN.md); arquitetura em [ARCHITECTURE.md](ARCHITECTURE.md).

## Rodar local
```bash
cd services/agent-api
cp ../../.env.example .env          # preencha as variáveis do agent-api
uv sync
uv run alembic upgrade head         # cria as tabelas no Postgres
uv run fastapi dev                  # Swagger em http://127.0.0.1:8000/docs
```
No Windows, o driver async do Postgres (psycopg) não funciona com o event loop padrão; se o
`fastapi dev` falhar ao conectar, rode via WSL/Docker ou use `uvicorn --loop` com `SelectorEventLoop`.

```bash
cd services/whatsapp-gateway
uv sync && uv run fastapi dev --port 8001
```

## Testar
Em cada serviço: `uv run pytest && uv run mypy src && uv run ruff check .`

## Deploy (FastAPI Cloud)
1. Em cada serviço: `uv run fastapi run` (simula produção) e depois `uv run fastapi deploy`.
2. Configure as variáveis de ambiente de cada app (painel ou `fastapi cloud env`).
3. No console da Green API, aponte o webhook para `https://<gateway>/webhooks/green-api`
   com o `webhookUrlToken` igual a `GREEN_WEBHOOK_TOKEN`.
4. No GitHub, crie os secrets `AGENT_API_URL` e `INTERNAL_API_KEY` para o cron da missão diária.

## Comandos no WhatsApp
`/revisar` · `/missao` · `/progresso` · `/voz on|off`
