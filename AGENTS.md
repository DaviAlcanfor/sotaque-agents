# AGENTS.md

## Projeto
Sotaque (Idioma em Contexto): tutor de idiomas (A1–B2) para brasileiros, via WhatsApp.
Idiomas: francês, chinês, árabe e inglês; o idioma é dado do aluno (`domain/languages.py`),
nunca hardcoded em prompts ou nós. Prompts recebem o idioma pelo perfil (`learner.language`).
Dois serviços: `services/agent-api` (Pydantic AI + FastAPI) e `services/whatsapp-gateway`
(webhook da WhatsApp Cloud API da Meta). Leia ARCHITECTURE.md antes de qualquer mudança estrutural.

## Regras obrigatórias
- Python 3.12, tipagem completa. `mypy --strict` e `ruff check` precisam passar.
- Nunca use `Any` sem comentário explicando o motivo. Prefira `TypedDict`, `Protocol`, `Literal`.
- Contratos HTTP são modelos Pydantic em `schemas/`. Não retorne `dict` cru em rotas.
- Lógica pedagógica só no `agent-api`. O gateway apenas traduz formatos.
- Cada agente é um YAML em `agent_api/prompts/` (instruções em template `{{variavel}}`, `model_settings`, `capabilities`, `metadata.role` e `metadata.version`). Nunca escreva prompt inline em Python.
- Agentes só são criados em `llm/agents.py` via `load_agent` (`llm/factory.py`). Não instancie modelos em outro lugar.
- Nomes de modelos vêm de `Settings`, nunca hardcoded.
- Segredos só via variáveis de ambiente. Nunca logue tokens, chatIds completos ou áudio.

## Comandos (dentro da pasta do serviço)
- Instalar: `uv sync`
- Rodar local: `uv run fastapi dev`
- Testes: `uv run pytest`
- Tipos: `uv run mypy src`
- Lint: `uv run ruff check . && uv run ruff format --check .`
- Migrações (agent-api): `uv run alembic upgrade head`
- Deploy: `uv run fastapi deploy`

## Ao criar uma feature
1. Atualize `docs/features.md` com o comportamento esperado.
2. Crie/ajuste o nó em `tutor/nodes/` (um `BaseNode` do pydantic-graph) e a rota em `Route` (`tutor/graph.py`).
3. Escreva teste com modelo falso (`FunctionModel` + `agent.override`, veja `tests/conftest.py`) antes de testar com modelo real.
4. Se mudar contrato HTTP, atualize os dois serviços no mesmo PR.

## Não faça
- Não adicione dependência sem justificar no PR.
- Não mande mensagem proativa para números fora da allowlist.
- Não acople o agent-api a qualquer detalhe da API da Meta.
