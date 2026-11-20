# Deploy e como testar

## O que já foi validado (sem contas externas)

| Verificado | Como |
|---|---|
| 149 testes do agent-api e 17 do gateway, `mypy --strict`, `ruff` | `uv run pytest` em cada serviço, também no Python 3.12 |
| Migração Alembic em **Postgres real** | `alembic upgrade head` em um Postgres local |
| App sobe com `fastapi run` (entrypoint com layout `src/`), cria as tabelas do checkpointer | Rodou contra o Postgres local |
| Fluxo completo pela API HTTP: escolha de idioma, alfabeto com imagens, revisão, quiz, `/sair`, `/nivel`, `/lembretes`, `/prova`, `/anki`, progresso | 20 checks ponta a ponta, estado persistido no Postgres |
| Contrato gateway ↔ agent-api, rodando os dois serviços: webhook com token, allowlist, dedup, imagens antes do texto, `/progresso`, `/voz`, `/anki`, `/outbound` | Gateway real + agent-api real + uma Green API falsa que registra o que recebe |

## O que só dá para validar com as suas contas

| Pendência | Quando você descobre |
|---|---|
| `with_structured_output` do `anthropic/claude-haiku-5.5` pelo AI Gateway | Primeira conversa com um idioma já em onboarding |
| `/audio/transcriptions` e `/audio/speech` do AI Gateway (se não existirem, trocar por Groq Whisper) | Mandar um áudio |
| TTS sai em OGG/Opus e vira **bolha de voz** | `/voz on` e conversar |
| Formato do token do webhook da Green API (`Authorization: Bearer`) | Primeira mensagem real |
| Imagens com legenda e `.apkg` via `sendFileByUpload` | `/alfabeto` e `/anki` |
| `perplexity/sonar` devolve `citations`/`search_results` pelo gateway | `/criadores` |
| Qualidade das respostas em chinês e árabe | Conversar e pedir a um falante para conferir |

## Passo a passo

### 1. Contas (você)
- **Neon** (ou Supabase): crie um projeto e copie a connection string **direta** (não a "pooled"), com `sslmode=require`.
- **Vercel AI Gateway**: crie a chave (`AI_GATEWAY_API_KEY`).
- **Green API**: crie a instância (plano Developer) e escaneie o QR com o **chip secundário**.
- Um segredo longo para `INTERNAL_API_KEY` (ex.: `openssl rand -hex 32`). É o mesmo nos dois serviços.

### 2. Banco
```powershell
cd services/agent-api
$env:DATABASE_URL = "postgresql://...sslmode=require"
uv run alembic upgrade head
```

### 3. Teste local, em degraus (do mais barato ao mais real)
1. **Sem nenhuma conta:** `uv run pytest` em cada serviço.
2. **agent-api com banco real e chave falsa:** `.env` com `DATABASE_URL`, `INTERNAL_API_KEY`, `AI_GATEWAY_API_KEY=fake`; `uv run python run_local.py` (Windows) e abra http://127.0.0.1:8000/docs. Funcionam sem LLM: menu de idioma, `/idioma`, `/ajuda`, `/lembretes`, `/nivel`, `/prova` e `/anki`. O `/alfabeto`, `/revisar` e `/quiz` também funcionam, mas só depois do onboarding.
3. **Com a chave real do AI Gateway:** no Swagger, `POST /v1/conversations/{user_id}/messages` com `{"text": "oi"}`, depois `{"text": "francês"}`, e responda o onboarding. Isso valida o Haiku estruturado, a correção e a conversa.
4. **Áudio:** `POST /v1/conversations/{user_id}/audio` com um `.ogg`. Valida o STT.
5. **WhatsApp:** só depois do deploy (passo 4), que dá a URL pública do webhook.

### 4. Deploy no FastAPI Cloud
Em cada serviço (o login abre o navegador; só você consegue fazer):

```powershell
cd services/agent-api
uv run fastapi cloud login
uv run fastapi deploy          # o primeiro uso cria o app
uv run fastapi cloud env set AI_GATEWAY_API_KEY "..." --secret
uv run fastapi cloud env set DATABASE_URL "postgresql://..." --secret
uv run fastapi cloud env set INTERNAL_API_KEY "..." --secret

cd ../whatsapp-gateway
uv run fastapi deploy
uv run fastapi cloud env set GREEN_API_URL "https://<id>.api.greenapi.com"
uv run fastapi cloud env set GREEN_API_MEDIA_URL "https://<id>.media.greenapi.com"
uv run fastapi cloud env set GREEN_API_INSTANCE_ID "..."
uv run fastapi cloud env set GREEN_API_TOKEN "..." --secret
uv run fastapi cloud env set GREEN_WEBHOOK_TOKEN "..." --secret
uv run fastapi cloud env set ALLOWED_CHAT_IDS "5511999999999@c.us"   # o SEU número, com DDI
uv run fastapi cloud env set AGENT_API_URL "https://<agent-api>.fastapicloud.dev"
uv run fastapi cloud env set INTERNAL_API_KEY "..." --secret
```

Depois, volte ao agent-api e defina `GATEWAY_URL` com a URL do gateway (as mensagens proativas passam por ele).
Cada `env set` redeploya o app; use `--no-redeploy` nos primeiros e deixe o último redeployar.
Logs: `uv run fastapi cloud logs`.

### 5. Green API
No console da instância: webhook URL `https://<gateway>/webhooks/green-api`, `webhookUrlToken` igual a `GREEN_WEBHOOK_TOKEN`, e ligue só as notificações de mensagem recebida. Se o gateway responder 401 aos webhooks, confira no log como o token chega (PLAN.md §15).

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
- **Número do bot:** use o chip secundário e `ALLOWED_CHAT_IDS` só com você. Os lembretes vêm ligados (09h e 19h); `/lembretes off` desliga.
- **Neon pooled:** a connection string "pooled" passa por um pgbouncer; prefira a direta para evitar problemas com prepared statements.
- **Perda de resposta:** o gateway processa em `BackgroundTasks`; se o processo reiniciar no meio de um turno, a resposta daquele turno pode se perder (aceitável no MVP).
- **Várias instâncias:** o lock por usuário e a deduplicação são em memória. Com mais de uma instância, mover para o Postgres.
