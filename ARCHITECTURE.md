# ARCHITECTURE.md

## 1. Contexto
Tutor de idiomas para uso pessoal, entregue pelo WhatsApp (Cloud API oficial da Meta) ou Telegram.

## 2. Serviços
| Serviço | Responsabilidade | Deploy |
|---|---|---|
| core-api | Núcleo do app: conta (allauth headless), catálogo, matrículas; depois estudo, progresso e cartões ([ADR 0009](docs/decisions/0009-core-api-django.md)) | Railway |
| agent-api | Tutor (Pydantic AI), regras pedagógicas, STT/TTS, persistência | FastAPI Cloud |
| whatsapp-gateway | Webhook da Meta, allowlist, dedup, formatação, envio | FastAPI Cloud |

## 3. Contrato agent-api (v1)
Auth: header `X-Internal-Key` em todas as rotas, menos `/health`.

| Rota | Entrada | Saída |
|---|---|---|
| `POST /v1/conversations/{user_id}/messages` | `MessageIn` | `AgentReply` |
| `POST /v1/conversations/{user_id}/audio` | multipart `file` | `AgentReply` (com `transcript`) |
| `GET /v1/learners/{user_id}` | — | `LearnerProfileOut` |
| `PATCH /v1/learners/{user_id}/preferences` | `PreferencesIn` | `LearnerProfileOut` |
| `GET /v1/learners/{user_id}/progress` | — | `ProgressOut` |
| `POST /v1/tutor/turns` (core-api, sem estado) | `TurnContext` | `TurnProposal` |
| `POST /v1/tutor/transcriptions` (core-api, sem estado) | `TranscriptionIn` | `TranscriptionOut` |
| `POST /v1/tutor/live-sessions` (core-api, modo ao vivo) | `LiveContext` | `LiveSession` (chave efêmera do OpenAI Realtime) |
| `POST /internal/missions/dispatch` (cron diário) | — | `DispatchResult` |
| `POST /internal/reminders/dispatch` (cron de hora em hora) | — | `DispatchResult` |

Contrato whatsapp-gateway: `GET /webhooks/whatsapp` (handshake `hub.verify_token`), `POST /webhooks/whatsapp`
(assinatura `X-Hub-Signature-256`) e `POST /outbound` (`X-Internal-Key`, só para números da allowlist).
Mensagem proativa fora da janela de 24h da Meta cai no template aprovado (`META_NUDGE_TEMPLATE`).

O gateway mantém uma cópia dos modelos de resposta em `agent_client.py`, e o core-api em `learning/tutor.py`. Mudou o contrato, mudam os dois.

## 4. Tutor
`run_turn → tutor_graph: Route → Onboarding | Correct → Converse | Review | Quiz | Exam | Mission | Alphabet | Cancel`
O grafo é do pydantic-graph (`tutor/graph.py`; `print(tutor_graph)` gera o Mermaid). Cada nó em `tutor/nodes/` é um `BaseNode` que lê `TutorState` e termina em `End[Outcome]`. `Route` é determinístico e testável sem LLM.
Os agentes ficam em YAML (`prompts/*.yaml`), carregados com `AgentSpec.from_file` + `Agent.from_spec` em `llm/agents.py`; o `deps` de todos é o `PromptContext`, que preenche os templates `{{variavel}}`. O modelo vem de `Settings` pelo `metadata.role` do YAML (`VercelProvider`).
`/criadores` usa a capability `WebSearch` do Pydantic AI (busca nativa quando o modelo tem; senão DuckDuckGo).
O modo de prática pendente (`Pending`: cartão, quiz ou simulado) fica em `learners.pending`; o histórico, em `chat_messages` (janela de 20 falas). Ambos são por (usuário, idioma).

Comandos: `/idioma` é resolvido no agent-api antes do tutor (sem LLM); `/revisar`, `/missao`, `/alfabeto`, `/quiz`, `/simulado` e `/sair` entram no tutor (e têm prioridade sobre um modo pendente, que descartam).
`AgentReply.images` (PNG base64 + legenda) carrega as lições de alfabeto e as perguntas de cartões de alfabeto;
o `Outcome` guarda só os símbolos (`lesson_symbols`/`quiz_symbols`) e `run_turn` monta as imagens. `/voz on|off` e `/progresso` são resolvidos
no gateway chamando as rotas de `learners` (não precisam de LLM).

## 5. Dados
`users` (idioma ativo, `/voz`), `learners` (perfil e modo pendente por usuário e idioma), `review_cards`, `missions`, `chat_messages` (Alembic).
As tabelas `checkpoints*` do antigo LangGraph não são mais usadas e podem ser apagadas.
A deduplicação por id da mensagem (`wamid`) fica em memória no gateway (sem banco).

## 6. Decisões
Ver `docs/decisions/`.

## 7. Riscos conhecidos
- Janela de 24h da Meta: texto livre só até 24h depois da última mensagem do aluno; depois, só template aprovado. O conteúdo proativo gerado fora da janela é descartado (ver `deliver_proactive`).
- Número de teste da Meta aceita no máximo 5 destinatários verificados → allowlist com o seu número.
- Webhook reenviado → dedup por `wamid` (memória; um restart pode reprocessar).
- `BackgroundTasks` perde a resposta se o processo reiniciar no meio.
