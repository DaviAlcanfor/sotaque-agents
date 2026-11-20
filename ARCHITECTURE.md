# ARCHITECTURE.md

## 1. Contexto
Tutor de inglês para uso pessoal, entregue pelo WhatsApp. Canal não oficial (Green API).

## 2. Serviços
| Serviço | Responsabilidade | Deploy |
|---|---|---|
| agent-api | Grafo LangGraph, regras pedagógicas, STT/TTS, persistência | FastAPI Cloud |
| whatsapp-gateway | Webhook Green API, allowlist, dedup, formatação, envio | FastAPI Cloud |

## 3. Contrato agent-api (v1)
Auth: header `X-Internal-Key` em todas as rotas, menos `/health`.

| Rota | Entrada | Saída |
|---|---|---|
| `POST /v1/conversations/{user_id}/messages` | `MessageIn` | `AgentReply` |
| `POST /v1/conversations/{user_id}/audio` | multipart `file` | `AgentReply` (com `transcript`) |
| `GET /v1/learners/{user_id}` | — | `LearnerProfileOut` |
| `PATCH /v1/learners/{user_id}/preferences` | `PreferencesIn` | `LearnerProfileOut` |
| `GET /v1/learners/{user_id}/progress` | — | `ProgressOut` |
| `POST /internal/missions/dispatch` (cron diário) | — | `DispatchResult` |
| `POST /internal/reminders/dispatch` (cron de hora em hora) | — | `DispatchResult` |

Contrato whatsapp-gateway: `POST /webhooks/green-api` (token Bearer da Green API) e
`POST /outbound` (`X-Internal-Key`, só para chats da allowlist).

O gateway mantém uma cópia dos modelos de resposta em `agent_client.py`. Mudou o contrato, mudam os dois.

## 4. Grafo
`START → route() → onboarding | correct → converse | review | mission → END`
Estado persistido por `thread_id = "{user_id}:{idioma}"` (AsyncPostgresSaver). O roteamento é determinístico.

Comandos: `/idioma` é resolvido no agent-api antes do grafo (sem LLM); `/revisar`, `/missao` e `/alfabeto` entram no grafo (e têm prioridade sobre um cartão de revisão pendente, que descartam).
`AgentReply.images` (PNG base64 + legenda) carrega as lições de alfabeto e as perguntas de cartões de alfabeto;
o grafo guarda só os símbolos (`lesson_symbols`/`quiz_symbols`) e `run_turn` monta as imagens, para o checkpoint não gravar PNGs. `/voz on|off` e `/progresso` são resolvidos
no gateway chamando as rotas de `learners` (não precisam de LLM).

## 5. Dados
`users` (idioma ativo, `/voz`), `learners` (perfil por usuário e idioma), `review_cards`, `missions` (Alembic) + tabelas do checkpointer.
A deduplicação por `idMessage` fica em memória no gateway (sem banco).

## 6. Decisões
Ver `docs/decisions/`.

## 7. Riscos conhecidos
- Banimento do número do bot (canal não oficial) → chip secundário, volume baixo, só allowlist.
- Plano grátis da Green API: 3 chats → allowlist com o seu número.
- Webhook reenviado → dedup por idMessage (memória; um restart pode reprocessar).
- `BackgroundTasks` perde a resposta se o processo reiniciar no meio.
