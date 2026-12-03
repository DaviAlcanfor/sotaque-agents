# Deploy e como testar

## Estado atual

**Hoje no ar:** https://sotaque-agent-api.fastapicloud.dev (FastAPI Cloud, banco no Neon, branch `production`).
**Indo para o Railway** (decisão de 2026-12-03, junto com o core-api e os gateways em Go): um provedor só, com as variáveis compartilhadas do Railway no lugar de colar o mesmo segredo em vários painéis. O passo a passo novo está em "Deploy no Railway"; o do FastAPI Cloud fica até a troca.
**Gateways disponíveis:**
- `sotaque-channels/telegram-gateway`: usa a Bot API oficial do Telegram (grátis, zero risco de ban, sem segundo chip). Permite testar direto do PC com `poll_local.py` ou publicar no FastAPI Cloud via webhook.
- `sotaque-channels/whatsapp-gateway`: usa a WhatsApp Cloud API oficial da Meta (requer app na Meta for Developers e um número; o número de teste da Meta serve).

Sem um gateway publicado e `GATEWAY_URL` configurado no `agent-api`, não há missão diária nem lembretes proativos.

## O que já foi validado

| Verificado | Como |
|---|---|
| Testes do agent-api e do gateway, `mypy --strict`, `ruff` (agent-api também no Python 3.12) | `uv run pytest` em cada serviço |
| Migração Alembic no **Postgres do Neon** (PostgreSQL 18) | `alembic upgrade head` com a conexão direta |
| App sobe com `fastapi run` (entrypoint com layout `src/`) e foi **publicado** no FastAPI Cloud | `fastapi deploy` |
| **LLMs reais pelo AI Gateway**: onboarding, correção estruturada (`claude-haiku-5.5`), conversa (`gpt-6-luna`) | Conversa de ponta a ponta contra o app publicado |
| **Voz real**: TTS `openai/tts-1` devolve **OGG/Opus** (contêiner `OggS` + `OpusHead`, sem ffmpeg) e STT transcreve OGG | Ida e volta TTS → STT, e `/audio` no app publicado |
| **Busca na web** (antes `perplexity/sonar`; hoje capability `WebSearch` + DuckDuckGo, **ainda não validada com o modelo real**) | O agente pede as URLs no texto e o código descarta links que dão 404 |
| Fluxo pela API HTTP: idioma, alfabeto com imagens, revisão, quiz, `/sair`, `/nivel`, `/lembretes`, `/prova`, `/anki`, progresso | 20 checks ponta a ponta com estado no Postgres |
| Contrato gateway ↔ agent-api rodando os dois serviços | Gateway real + agent-api real + uma API da Meta falsa (histórico: validado com a Green API antes da migração) |

### Correções que a validação real forçou
- O AI Gateway **não** tem `/v1/audio/speech` nem `/v1/audio/transcriptions` (404). A voz usa `/v4/ai/speech-model` e `/v4/ai/transcription-model`, com JSON e áudio em base64 (não multipart). O código foi reescrito (`audio/gateway.py`) e coberto por testes.
- O STT padrão passou a ser `openai/gpt-transcribe` (a documentação da Vercel o recomenda no lugar do Whisper).
- O onboarding terminava sem explicar os comandos (`onboarding-v5`).

## O que ainda só dá para validar com a Meta (após a migração, nada disto foi testado contra a Meta real)

| Pendência | Quando você descobre |
|---|---|
| Handshake do webhook (`hub.verify_token`) e assinatura `X-Hub-Signature-256` | Ao cadastrar a URL no painel |
| Template aprovado e fallback da janela de 24h (erro 131047) | Missão/lembrete depois de 24h sem falar com o bot |
| Versão da Graph API (`META_GRAPH_VERSION`, padrão `v23.0`) | Se a Meta recusar, confira a versão atual no painel |
| A nota de voz OGG/Opus aparece como **bolha de voz** | `/voz on` e conversar |
| Imagens com legenda e `.apkg` via `sendFileByUpload` | `/alfabeto` e `/anki` |
| Qualidade das respostas em chinês e árabe | Conversar e pedir a um falante para conferir |

## Passo a passo

### 1. Contas (você)
- **Neon** (ou Supabase): crie um projeto e copie a connection string **direta** (não a "pooled"), com `sslmode=require`.
- **Vercel AI Gateway**: crie a chave (`AI_GATEWAY_API_KEY`).
- **Meta for Developers**: crie um app do tipo Business, adicione o produto WhatsApp e, em *API Setup*, copie o `Phone number ID` e gere um token permanente (usuário do sistema). O número de teste da Meta aceita até 5 destinatários, que você verifica no próprio painel. Em *App settings > Basic*, copie o `App Secret`.
- **Template** (WhatsApp Manager > Message templates): crie `estudo_lembrete`, categoria *Utility*, idioma `pt_BR`, sem variáveis, ex.: "Oi! Hora de estudar 📚 Mande /missao ou /revisar para começar." Precisa de aprovação.
- Um segredo longo para `INTERNAL_API_KEY` (ex.: `openssl rand -hex 32`). É o mesmo nos dois serviços.

### 2. Banco
```powershell
$env:DATABASE_URL = "postgresql://...sslmode=require"
uv run alembic upgrade head
```

### 3. Teste local, em degraus (do mais barato ao mais real)
1. **Sem nenhuma conta:** `uv run pytest` em cada serviço.
2. **agent-api com banco real e chave falsa:** `.env` com `DATABASE_URL`, `INTERNAL_API_KEY`, `AI_GATEWAY_API_KEY=fake`; `uv run python run_local.py` (Windows) e abra http://127.0.0.1:8000/docs. Funcionam sem LLM: menu de idioma, `/idioma`, `/ajuda`, `/lembretes`, `/nivel`, `/prova` e `/anki`. O `/alfabeto`, `/revisar` e `/quiz` também funcionam, mas só depois do onboarding.
3. **Com a chave real do AI Gateway:** no Swagger, `POST /v1/conversations/{user_id}/messages` com `{"text": "oi"}`, depois `{"text": "francês"}`, e responda o onboarding. Isso valida o Haiku estruturado, a correção e a conversa.
4. **Áudio:** `POST /v1/conversations/{user_id}/audio` com um `.ogg`. Valida o STT.
5. **WhatsApp:** só depois do deploy (passo 4), que dá a URL pública do webhook.
6. **Telegram (protótipo local sem deploy):**
   - Crie o bot no `@BotFather` (`/newbot`) e copie o token.
   - Pegue o seu `chat_id` numérico no `@userinfobot` (ou envie uma mensagem pro bot e veja em `https://api.telegram.org/bot<TOKEN>/getUpdates`).
   - Crie `sotaque-channels/telegram-gateway/.env` com `TELEGRAM_BOT_TOKEN`, `ALLOWED_CHAT_IDS`, `AGENT_API_URL=https://sotaque-agent-api.fastapicloud.dev` e `INTERNAL_API_KEY`.
   - Rode `cd sotaque-channels/telegram-gateway && uv sync && uv run python poll_local.py` e mande `/start` no Telegram.

### 4. Deploy no Railway
Um projeto `sotaque` com um serviço por repositório. Cada repositório tem o `railway.json` (build, pré-deploy, start e health check).

1. **Variáveis compartilhadas** (Project Settings > Shared Variables), definidas uma vez e referenciadas nos serviços com `${{shared.NOME}}`: `INTERNAL_API_KEY` e `LOGFIRE_TOKEN` (chave do Logfire só com "Send telemetry").
2. **agents** (este repositório): `AI_GATEWAY_API_KEY`, `DATABASE_URL` (Neon, conexão direta), `INTERNAL_API_KEY=${{shared.INTERNAL_API_KEY}}`, `LOGFIRE_TOKEN=${{shared.LOGFIRE_TOKEN}}`, `CORE_API_URL=https://${{core-api.RAILWAY_PUBLIC_DOMAIN}}` e `GATEWAY_URL` (o gateway que entrega missões e lembretes). O pré-deploy roda `alembic upgrade head`.
3. **core-api:** ver o README do `sotaque-core-api`; de novo aqui: `AGENT_API_URL=https://${{agents.RAILWAY_PUBLIC_DOMAIN}}` e a mesma `INTERNAL_API_KEY`.
4. **Gateways:** ver o `AGENTS.md` do `sotaque-channels`.

Depois de ver o Railway respondendo em `/health`, troque `AGENT_API_URL` nos gateways e nos crons do GitHub e desligue o app do FastAPI Cloud.

### 4b. Deploy no FastAPI Cloud (atual, até a troca)
Em cada serviço (o login abre o navegador; só você consegue fazer):

```powershell
uv run fastapi cloud login
uv run fastapi deploy          # o primeiro uso cria o app
uv run fastapi cloud env set AI_GATEWAY_API_KEY "..." --secret
uv run fastapi cloud env set DATABASE_URL "postgresql://..." --secret
uv run fastapi cloud env set INTERNAL_API_KEY "..." --secret

cd ../whatsapp-gateway
uv run fastapi deploy
uv run fastapi cloud env set META_ACCESS_TOKEN "..." --secret
uv run fastapi cloud env set META_PHONE_NUMBER_ID "..."
uv run fastapi cloud env set META_APP_SECRET "..." --secret
uv run fastapi cloud env set META_VERIFY_TOKEN "..." --secret   # você inventa
uv run fastapi cloud env set ALLOWED_NUMBERS "5511999999999"   # o SEU número, com DDI, só dígitos
uv run fastapi cloud env set AGENT_API_URL "https://<agent-api>.fastapicloud.dev"
uv run fastapi cloud env set INTERNAL_API_KEY "..." --secret
```

Depois, volte ao agent-api e defina `GATEWAY_URL` com a URL do gateway (as mensagens proativas passam por ele).
Cada `env set` redeploya o app; use `--no-redeploy` nos primeiros e deixe o último redeployar.
Logs: `uv run fastapi cloud logs`.

Para publicar o **Telegram** em vez do WhatsApp:
```powershell
cd sotaque-channels/telegram-gateway
uv run fastapi deploy
uv run fastapi cloud env set TELEGRAM_BOT_TOKEN "..." --secret --no-redeploy
uv run fastapi cloud env set TELEGRAM_WEBHOOK_SECRET "..." --secret --no-redeploy
uv run fastapi cloud env set ALLOWED_CHAT_IDS "123456789" --no-redeploy
uv run fastapi cloud env set AGENT_API_URL "https://<agent-api>.fastapicloud.dev" --no-redeploy
uv run fastapi cloud env set INTERNAL_API_KEY "..." --secret
```
Depois registre o webhook no Telegram (substituindo `<TOKEN>`, `<GATEWAY>` e `<SECRET>`):
`https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://<GATEWAY>/webhooks/telegram&secret_token=<SECRET>`
E defina `GATEWAY_URL=https://<GATEWAY>` no `agent-api` para habilitar `/missao` e `/lembretes`.

### 5. Webhook da Meta
No app, *WhatsApp > Configuration*: *Callback URL* `https://<gateway>/webhooks/whatsapp`, *Verify token* igual a `META_VERIFY_TOKEN`, e assine o campo `messages`. Se o gateway responder 403 no handshake, o verify token não confere; 401 nos POSTs significa que o `META_APP_SECRET` está errado.

### 6. Crons (GitHub)
Secrets do repositório: `AGENT_API_URL` e `INTERNAL_API_KEY`. Teste na hora:
```bash
gh workflow run study-reminders.yml
gh workflow run daily-mission.yml
```

### 7. Teste de fumaça no WhatsApp
1. Mande "oi" do seu número: deve vir o menu de idiomas.
2. Escolha um idioma e responda o onboarding.
3. Converse uma frase com erro: deve vir a correção formatada.
4. `/revisar`, `/quiz`, `/progresso`, `/voz on` + uma frase (bolha de voz?), um áudio seu, `/anki`.
5. Em chinês ou árabe: `/alfabeto` (imagens chegam?).

## Cuidados
- **Número do bot:** deixe `ALLOWED_NUMBERS` só com você. Os lembretes vêm ligados (09h e 19h); `/lembretes off` desliga.
- **Neon pooled:** a connection string "pooled" passa por um pgbouncer; prefira a direta para evitar problemas com prepared statements.
- **Perda de resposta:** o gateway processa em `BackgroundTasks`; se o processo reiniciar no meio de um turno, a resposta daquele turno pode se perder (aceitável no MVP).
- **Várias instâncias:** o lock por usuário e a deduplicação são em memória. O histórico de conversa e o modo pendente já ficam no Postgres. Com mais de uma instância, mover para o Postgres.
