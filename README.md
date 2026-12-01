<div align="center">

<p>
  <img src="docs/assets/banner.svg" alt="Sotaque: seu tutor de idiomas no Telegram e WhatsApp" width="720">
</p>

<br>

<p>
  <strong>Converse no idioma que você está aprendendo, receba correções na hora e transforme cada erro em revisão espaçada.</strong>
</p>

<p>
  Feito para brasileiros, do nível <strong>A1 ao B2</strong>:<br>
  🇫🇷 Francês · 🇪🇸 Espanhol · 🇮🇹 Italiano · 🇬🇧 Inglês · 🇨🇳 Chinês · 🇸🇦 Árabe
</p>

<p>
  Para chinês e árabe, uma <strong>trilha de alfabeto com imagens</strong> ensina os símbolos e a ordem dos traços.
</p>

<br>

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Pydantic AI](https://img.shields.io/badge/Pydantic_AI-E92063?logo=pydantic&logoColor=white)](https://ai.pydantic.dev/)
[![Postgres](https://img.shields.io/badge/Postgres-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![mypy: strict](https://img.shields.io/badge/mypy-strict-2A6DB2)](https://mypy-lang.org/)
[![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64?logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

<br>

[Como funciona](#-como-funciona) ·
[Idiomas](#-idiomas) ·
[Funcionalidades](#-funcionalidades) ·
[Arquitetura](#-arquitetura) ·
[Começando](#-começando) ·
[Deploy](#-deploy) ·
[Documentação](#-documentação)

</div>

---

## 💡 Sobre o projeto

A maioria dos apps de idiomas ensina frases soltas. O **Sotaque** faz o contrário: você conversa com um parceiro de prática no **Telegram** ou no **WhatsApp**, fala sobre o que gosta (jogos, séries, música, trabalho) e aprende com os próprios erros.

A cada mensagem, o Sotaque:
- **Corrige até 3 erros** com uma explicação curta em português;
- **Continua a conversa** no idioma escolhido, ajustado ao seu nível;
- **Transforma cada erro em cartão de revisão** (sistema Leitner) e mantém o hábito com missões diárias e lembretes.

> **Uso pessoal.** Os gateways protegem o bot com **allowlist** para responder apenas aos seus IDs autorizados.

---

## 💬 Como funciona

```text
Você     ▸ Hier, je vais à l'école

Camille  ▸ ✏️ Correções
           • "je vais" → "je suis allé"
             Para o passado, use o passé composé.

           Super ! Qu'est-ce que tu as fait à l'école ? 🏫
```

Você também pode mandar uma **nota de voz**: o Sotaque transcreve, mostra o que entendeu, corrige e responde (opcionalmente, também por áudio).

---

## 🌍 Idiomas

Cada idioma tem seu próprio parceiro, perfil, histórico de conversa, cartões de revisão e streak. Troque quando quiser com `/idioma` sem perder o progresso dos outros.

| Idioma | Parceiro(a) | Alfabeto | Apoio ao iniciante |
|---|---|---|---|
| 🇫🇷 Francês | Camille | Latino | Francês padrão com acentos corretos |
| 🇪🇸 Espanhol | Lucía | Latino | Espanhol latino-americano; alerta de falsos amigos |
| 🇮🇹 Italiano | Giulia | Latino | Italiano padrão; alerta de falsos amigos |
| 🇬🇧 Inglês | Sam | Latino | Inglês cotidiano |
| 🇨🇳 Chinês (mandarim) | Lin | **Diferente** | Simplificado (HSK 1–2) + **pinyin** com tons |
| 🇸🇦 Árabe (padrão moderno) | Layla | **Diferente** | Escrita árabe (Fusha) + **transliteração** |

Adicionar um idioma novo exige apenas uma entrada em [`domain/languages.py`](services/agent-api/src/agent_api/domain/languages.py).

### 🔤 Trilha de alfabeto (chinês e árabe)

Idiomas com escrita diferente do português liberam o comando `/alfabeto`, com lições de **3 símbolos por vez em imagem**:

- 🇸🇦 **Árabe:** mostra a letra nas **4 formas** (isolada, inicial, medial e final), com nome, som, dica em português e palavra de exemplo.
- 🇨🇳 **Chinês:** mostra a **ordem dos traços** quadro a quadro (traço novo em vermelho e numerado), com pinyin, tom e significado.

Cada símbolo visto vira um cartão de revisão: `/revisar` envia a imagem sem a resposta para você responder o nome/som (árabe) ou pinyin/significado (chinês). A correção é determinística — sem LLM e sem custo — aceitando variações como `hǎo`, `hao3` e `HAO` ([ADR 0005](docs/decisions/0005-alphabet-learning.md)).

---

## ✨ Funcionalidades

### Conversa e imersão
- 👋 **Onboarding guiado** — coleta nome, nível (A1–B2) e interesses em português, uma pergunta por vez.
- ✏️ **Conversa + correção** — corrige até 3 erros por mensagem e responde no idioma alvo, no seu nível (`/nivel`).
- 🎧 **Voz de entrada e saída** — transcreve áudio no idioma ativo e responde em nota de voz OGG/Opus quando `/voz on` está ativo.
- 🎬 **Criadores (`/criadores`)** — busca YouTubers, streamers e podcasts no idioma (ex.: `/criadores valorant, o equivalente do tck10 no Brasil`), mostrando apenas resultados com fonte verificável.

### Memorização e hábito
- 🔁 **Revisão espaçada (`/revisar`)** — sistema Leitner de 5 caixas (1, 2, 4, 7 e 15 dias), sem LLM para agendar.
- ❓ **Quiz (`/quiz`)** — 5 perguntas de múltipla escolha (`A`/`B`/`C`/`D`) com placar que contam como revisão.
- 🧠 **Macetes** — cartões com 3 erros ganham um macete de palavra-chave ([por quê](docs/memorization.md)).
- ⏰ **Lembretes (`/lembretes`)** — nos horários escolhidos (padrão 09h e 19h, Brasília), o bot já inicia a sessão se houver cartões vencidos ou lição de alfabeto pendente.
- 🎯 **Missão diária (`/missao`)** — desafio curto ligado aos seus interesses, enviado às 08:00 para manter o streak.
- 📦 **Exportação Anki (`/anki`)** — gera um baralho `.apkg` com seus cartões do idioma ativo para abrir no AnkiDroid.

### Progresso e provas
- 🔥 **Progresso (`/progresso`)** — mostra nível, streak, erros por categoria e próximo objetivo.
- 🎯 **Provas (`/prova`, `/simulado`)** — treino por critérios (escrita, fala, leitura ou vocabulário) com nota **estimada** (não oficial) para:
  - 🇬🇧 **Inglês:** TOEFL iBT, IELTS
  - 🇫🇷 **Francês:** DELF
  - 🇪🇸 **Espanhol:** DELE
  - 🇮🇹 **Italiano:** CILS
  - 🇨🇳 **Chinês:** HSK

---

## 🏗️ Arquitetura

O núcleo pedagógico fica isolado no `agent-api`; cada canal de mensagem é apenas um gateway fino que traduz formatos:

```text
 Telegram (Bot API) ──► telegram-gateway ──┐
                                           ├──HTTP──► agent-api ──► Postgres
 WhatsApp (Meta)   ──► whatsapp-gateway  ──┘          • Pydantic AI  • histórico
                                                      • STT / TTS    • perfis e cartões
                                                      • AI Gateway   • missões
```

- **`agent-api`**: tutor [Pydantic AI](https://ai.pydantic.dev/) com roteamento determinístico, memória por `(usuário, idioma)` e integração com STT/TTS/LLM.
- **`telegram-gateway`**: usa a Bot API oficial do Telegram (suporta polling local para testes e webhook em produção).
- **`whatsapp-gateway`**: integra com a WhatsApp Cloud API da Meta (assinatura do webhook, allowlist, deduplicação por `wamid` e formatação WhatsApp).

### Stack

| Camada | Tecnologia |
|---|---|
| API | FastAPI, Pydantic v2 |
| Orquestração | Pydantic AI + histórico e estado em Postgres |
| LLM, STT e TTS | [Vercel AI Gateway](https://vercel.com/ai-gateway) (`openai/gpt-6-luna`, `anthropic/claude-haiku-5.5`) |
| Banco | Postgres (Neon/Supabase), SQLAlchemy 2.0 async, Alembic |
| Canais | Telegram Bot API (oficial) e WhatsApp via [Cloud API oficial da Meta](https://developers.facebook.com/docs/whatsapp/cloud-api) |
| Qualidade | `uv`, `mypy --strict`, `ruff`, `pytest` |
| Deploy | FastAPI Cloud, cron via GitHub Actions |

---

## 🚀 Começando

### Pré-requisitos

- [uv](https://docs.astral.sh/uv/) e Python 3.12+
- Um banco Postgres (plano grátis do Neon ou Supabase) e uma chave do Vercel AI Gateway
- **Para testar no Telegram (recomendado para começar):** token de bot do `@BotFather`
- **Para rodar no WhatsApp:** app na Meta for Developers (o número de teste da Meta serve)

### 1. Subir o `agent-api`

```bash
cd services/agent-api
cp ../../.env.example .env      # preencha as variáveis do agent-api
uv sync
uv run alembic upgrade head     # cria as tabelas
uv run fastapi dev              # Swagger em http://127.0.0.1:8000/docs
```

> **Windows:** o driver async do Postgres (`psycopg`) não funciona com o event loop padrão do uvicorn. Use `uv run python run_local.py` no lugar de `fastapi dev`. Em Linux, Mac e no deploy, `fastapi run` funciona normalmente.

### 2. Escolher um gateway

#### Opção A: Telegram (protótipo local rápido, sem risco de ban)

```bash
cd services/telegram-gateway
# crie o .env com TELEGRAM_BOT_TOKEN, ALLOWED_CHAT_IDS, AGENT_API_URL e INTERNAL_API_KEY
uv sync
uv run python poll_local.py
```

#### Opção B: WhatsApp (Cloud API da Meta)

```bash
cd services/whatsapp-gateway
# preencha as variáveis META_* no .env
uv sync
uv run fastapi dev --port 8001
```

### Variáveis de ambiente

Veja todos os campos em [`.env.example`](.env.example):

| Serviço | Principais variáveis |
|---|---|
| `agent-api` | `AI_GATEWAY_API_KEY`, `DATABASE_URL`, `INTERNAL_API_KEY`, `GATEWAY_URL` |
| `telegram-gateway` | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `ALLOWED_CHAT_IDS`, `AGENT_API_URL`, `INTERNAL_API_KEY` |
| `whatsapp-gateway` | `META_ACCESS_TOKEN`, `META_PHONE_NUMBER_ID`, `META_APP_SECRET`, `META_VERIFY_TOKEN`, `ALLOWED_NUMBERS`, `AGENT_API_URL`, `INTERNAL_API_KEY` |

Os nomes dos modelos também são configuráveis (`MODEL_CONVERSATION`, `MODEL_STRUCTURED`, `MODEL_STT`, `MODEL_TTS`): trocar de modelo não exige alterar código.

---

## 🧪 Testes e qualidade

Em cada serviço (`services/agent-api`, `services/telegram-gateway` ou `services/whatsapp-gateway`):

```bash
uv run pytest                                      # testes sem rede (LLM falso)
uv run mypy src                                    # tipagem estrita
uv run ruff check . && uv run ruff format --check .
```

---

## ☁️ Deploy

Guia completo em [docs/deploy.md](docs/deploy.md):

1. Em cada serviço que for publicar: `uv run fastapi run` e depois `uv run fastapi deploy`.
2. Configure as variáveis de ambiente no FastAPI Cloud (`uv run fastapi cloud env set ...`).
3. Registre o webhook no canal escolhido (Telegram via `setWebhook` ou painel da Meta em *WhatsApp > Configuration*).
4. Configure os secrets `AGENT_API_URL` e `INTERNAL_API_KEY` no GitHub para os crons ([`daily-mission.yml`](.github/workflows/daily-mission.yml) e [`study-reminders.yml`](.github/workflows/study-reminders.yml)).
5. Defina `GATEWAY_URL` no `agent-api` apontando para o gateway publicado (para mensagens proativas).

---

## 🔒 Segurança e limites

- **Autenticação:** rotas internas exigem `X-Internal-Key`; webhooks validam o token do canal.
- **Allowlist:** os gateways só respondem (e só entregam `/outbound`) para IDs autorizados em `ALLOWED_CHAT_IDS` (Telegram) ou `ALLOWED_NUMBERS` (WhatsApp).
- **Logs limpos:** tokens, `chatId` completo e áudio nunca vão para o log.
- **Canal do WhatsApp (Meta):** texto livre só dentro de 24h da última mensagem do aluno; fora disso, só template aprovado (missão e lembretes caem no template). Detalhes em [docs/decisions/0008-whatsapp-cloud-api.md](docs/decisions/0008-whatsapp-cloud-api.md).
- **Qualidade por idioma:** respostas dependem do modelo; chinês e árabe merecem revisão de um falante.

---

## 🗺️ Roadmap

- [x] Multi-idioma (francês, espanhol, italiano, inglês, chinês, árabe), conversa com correção, onboarding, revisão espaçada, missão diária, progresso e voz
- [x] Trilha de alfabeto com imagens para chinês e árabe
- [x] Lembretes de estudo, quiz, macetes, níveis A1–B2, provas, criadores e exportação para Anki
- [x] Gateway do Telegram (Bot API oficial com polling local e webhook)
- [ ] Importar baralhos do Anki (`.apkg`) e enquetes nativas do WhatsApp no quiz
- [ ] Reconhecer escrita à mão (o aluno manda a foto do que desenhou)
- [ ] Treino de tons do chinês e mais caracteres além dos 24 iniciais
- [ ] Compreensão auditiva nas provas
- [ ] Validação ponta a ponta com WhatsApp e Postgres reais
- [ ] Ajuste fino dos prompts de chinês e árabe com feedback de uso real
- [ ] RAG com frases do Tatoeba e definições do Wiktionary (`pgvector`)
- [ ] Avaliação de pronúncia
- [ ] Novo gateway (Discord)
- [ ] App mobile (plano em [docs/app-mobile.md](docs/app-mobile.md))

---

## 📚 Documentação

| Documento | Conteúdo |
|---|---|
| [PLAN.md](PLAN.md) | Plano de execução original (escopo inicial: inglês) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Serviços, contratos HTTP e tutor |
| [AGENTS.md](AGENTS.md) | Regras para agentes de código |
| [CODE_STYLE.md](CODE_STYLE.md) | Padrões de código e tipagem |
| [docs/features.md](docs/features.md) | Especificação de cada funcionalidade |
| [docs/prompts.md](docs/prompts.md) | Catálogo e versões dos prompts |
| [docs/app-mobile.md](docs/app-mobile.md) | Plano do app mobile (versão futura) |
| [docs/memorization.md](docs/memorization.md) | Técnicas de memorização usadas (e as que ficaram de fora) |
| [docs/decisions/](docs/decisions/) | ADRs (Green API [substituída], Pydantic AI, Meta, dois serviços, modelos, multi-idioma, alfabeto, hábito/quiz/provas) |

---

## 📄 Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).

<div align="center">

Feito por [Davi Alcanfor](https://github.com/DaviAlcanfor)

</div>
