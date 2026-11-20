<div align="center">

<img src="docs/assets/banner.svg" alt="Sotaque: seu tutor de idiomas no WhatsApp" width="720">

Converse no idioma que você está aprendendo, receba correções na hora e transforme cada erro em revisão espaçada.
Feito para brasileiros, do nível **A1 ao B2**: 🇫🇷 Francês · 🇪🇸 Espanhol · 🇮🇹 Italiano · 🇬🇧 Inglês · 🇨🇳 Chinês · 🇸🇦 Árabe.
Para chinês e árabe, uma **trilha de alfabeto com imagens** ensina os símbolos e a ordem dos traços.

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![Postgres](https://img.shields.io/badge/Postgres-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![mypy: strict](https://img.shields.io/badge/mypy-strict-2A6DB2)](https://mypy-lang.org/)
[![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64?logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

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

A maioria dos apps de idiomas ensina frases soltas. O **Sotaque** faz o contrário: você conversa com um parceiro de prática que vive no seu WhatsApp, fala sobre o que você gosta (jogos, séries, música, trabalho) e aprende com os próprios erros.

A cada mensagem, o Sotaque **corrige até 3 erros** com uma explicação curta em português e **continua a conversa** no idioma escolhido, no seu nível. Os erros viram cartões de revisão, e uma missão diária mantém o hábito.

> **Projeto pessoal.** Hoje atende um aluno só (allowlist), usando um número secundário do WhatsApp via Green API.

## 💬 Como funciona

```text
Você     ▸ Hier, je vais à l'école

Camille  ▸ ✏️ Correções
           • "je vais" → "je suis allé"
             Para o passado, use o passé composé.

           Super ! Qu'est-ce que tu as fait à l'école ? 🏫
```

Você também pode mandar uma **nota de voz**: o Sotaque transcreve, mostra o que entendeu, corrige e responde (opcionalmente, também por voz).

## 🌍 Idiomas

Cada idioma tem seu próprio parceiro, perfil, histórico de conversa, cartões de revisão e streak. Troque quando quiser com `/idioma`.

| Idioma | Parceiro(a) | Alfabeto | Escrita e apoio ao iniciante |
|---|---|---|---|
| 🇫🇷 Francês | Camille | Latino | Francês padrão com acentos corretos |
| 🇪🇸 Espanhol | Lucía | Latino | Espanhol latino-americano; alerta para falsos amigos e portunhol |
| 🇮🇹 Italiano | Giulia | Latino | Italiano padrão; alerta para falsos amigos |
| 🇬🇧 Inglês | Sam | Latino | Inglês cotidiano |
| 🇨🇳 Chinês (mandarim) | Lin | **Different alphabet** | Caracteres simplificados, HSK 1–2 e **pinyin** com tons em toda frase |
| 🇸🇦 Árabe (padrão moderno) | Layla | **Different alphabet** | Escrita árabe (Fusha) com **transliteração** em toda frase |

Adicionar um idioma novo é uma entrada em [`domain/languages.py`](services/agent-api/src/agent_api/domain/languages.py): nome, parceiro, código do STT e regras de escrita.

### 🔤 Trilha de alfabeto (chinês e árabe)

Idiomas com escrita diferente do português ganham o comando `/alfabeto`, com lições de 3 símbolos por vez, **em imagem**:

| | O que a imagem mostra |
|---|---|
| 🇸🇦 **Árabe** | A letra nas **4 formas** (isolada, inicial, medial, final), com nome, som, dica em português e uma palavra de exemplo |
| 🇨🇳 **Chinês** | A **ordem dos traços** quadro a quadro, com o traço novo em vermelho e numerado, mais o pinyin com tom e o significado |

Cada símbolo visto vira um cartão de revisão: `/revisar` mostra a imagem (sem a resposta) e o aluno responde o nome ou som (árabe), ou o pinyin ou significado (chinês). A correção é determinística, sem LLM e sem custo, e aceita variações (`hǎo`, `hao3` e `HAO` valem o mesmo). Detalhes em [ADR 0005](docs/decisions/0005-alphabet-learning.md).

### ⏰ Estudo constante

Em vez de esperar você abrir um app, o Sotaque manda mensagem nos horários que você escolher (`/lembretes 9 13 20`, até 4 por dia, horário de Brasília). Se há cartões vencidos, a primeira pergunta já chega e a sua resposta é a resposta do cartão. Se não há, vem a próxima lição do alfabeto. Se não há nada a estudar, ele **não** manda nada.

> Mensagem proativa em canal não oficial aumenta o risco de ban: o padrão é de 2 por dia e você controla (`/lembretes off`).

### 🎬 Imersão: ache quem seguir

```text
Você  ▸ /criadores valorant, o equivalente do tck10 no Brasil

Bot   ▸ 🎬 Para acompanhar em Francês
        1. ... (YouTube): ...
        🔗 Fontes: ...
        ⚠️ Confira os canais nos links: a busca pode errar.
```

Usa o modelo `perplexity/sonar` pelo mesmo AI Gateway. Só aparece o que veio com **fonte**; sem fonte, o bot diz que não conseguiu confirmar.

### 🎯 Provas

`/prova delf` define a meta; `/simulado escrita|fala|leitura|vocabulario` gera uma tarefa no estilo da prova e devolve feedback por critérios (tarefa, coerência, vocabulário, gramática). É prática *no estilo* da prova, com nota **estimada**: não é nota oficial. Compreensão auditiva não está incluída.

| Idioma | Prova |
|---|---|
| 🇬🇧 Inglês | TOEFL iBT, IELTS |
| 🇫🇷 Francês | DELF |
| 🇪🇸 Espanhol | DELE |
| 🇮🇹 Italiano | CILS |
| 🇨🇳 Chinês | HSK |
| 🇸🇦 Árabe | (sem prova de referência ainda) |

## ✨ Funcionalidades

| | Funcionalidade | O que faz |
|---|---|---|
| 🌍 | **Escolha de idioma** (`/idioma`) | Primeiro contato pergunta o idioma; depois você alterna sem perder o progresso de nenhum |
| ⏰ | **Lembretes** (`/lembretes`) | O bot vem até você nos seus horários (padrão 09h e 19h) e já abre a sessão de revisão, como um Anki que puxa você |
| ❓ | **Quiz** (`/quiz`) | 5 perguntas de múltipla escolha (A, B, C ou D) com placar |
| 🧠 | **Macetes** | Cartão que você erra 3 vezes ganha um macete de palavra-chave ([por quê](docs/memorization.md)) |
| 📈 | **Níveis A1 a B2** (`/nivel`) | Conversa, correção e missões ajustadas ao nível |
| 🎯 | **Provas** (`/prova`, `/simulado`) | Treino no estilo de TOEFL, IELTS, DELF, DELE, CILS e HSK, com feedback por critérios |
| 🎬 | **Criadores** (`/criadores`) | Acha YouTubers, streamers e podcasts no idioma, até "o equivalente do fulano no Brasil" |
| 📦 | **Anki** (`/anki`) | Exporta seus cartões em `.apkg` para abrir no AnkiDroid |
| 🔤 | **Alfabeto** (`/alfabeto`) | Lições com imagens para árabe e chinês; os símbolos viram cartões de revisão |
| 👋 | **Onboarding** | Pergunta nome, nível e interesses em português, uma pergunta por vez (o nome é reaproveitado entre idiomas) |
| ✏️ | **Conversa + correção** | Corrige até 3 erros por mensagem e responde no idioma, no seu nível |
| 🔁 | **Revisão espaçada** (`/revisar`) | Cada erro vira um cartão no sistema Leitner (5 caixas), sem LLM para agendar |
| 🎯 | **Missão diária** (`/missao`) | Desafio curto ligado aos seus interesses, enviado todo dia às 08:00 no idioma ativo |
| 🔥 | **Streak e progresso** (`/progresso`) | Nível, sequência de dias, erros por categoria e próximo objetivo, por idioma |
| 🎧 | **Voz de entrada** | Transcrição de áudio (Whisper) no idioma ativo alimenta o mesmo fluxo do texto |
| 🔊 | **Voz de saída** (`/voz on\|off`) | Respostas em nota de voz OGG/Opus, desligadas por padrão |

## 🏗️ Arquitetura

Dois serviços FastAPI com responsabilidades bem separadas:

```text
 WhatsApp ──► Green API ──webhook──► whatsapp-gateway ──HTTP──► agent-api ──► Postgres
                                      • token + allowlist        • LangGraph    • checkpoints
                                      • dedup por idMessage      • STT / TTS    • usuários e perfis
                                      • formata para WhatsApp    • LLM via      • cartões, missões
                                                                   AI Gateway
```

- **`agent-api`**: o cérebro. Um grafo [LangGraph](https://langchain-ai.github.io/langgraph/) com roteamento determinístico (`onboarding → correção → conversa | revisão | missão`) e memória persistente por usuário **e idioma**.
- **`whatsapp-gateway`**: só traduz entre o formato da Green API e o do `agent-api`. Não tem regra pedagógica.

Essa separação mantém o núcleo agnóstico de canal: Telegram ou Discord entram depois como **só mais um gateway**.

### Stack

| Camada | Tecnologia |
|---|---|
| API | FastAPI, Pydantic v2 |
| Orquestração | LangGraph + checkpointer Postgres |
| LLM, STT e TTS | [Vercel AI Gateway](https://vercel.com/ai-gateway) (conversa `openai/gpt-6-luna`, estruturado `anthropic/claude-haiku-5.5`) |
| Banco | Postgres (Neon/Supabase), SQLAlchemy 2.0 async, Alembic |
| Canal | WhatsApp via [Green API](https://green-api.com/) |
| Qualidade | `uv`, `mypy --strict`, `ruff`, `pytest` |
| Deploy | FastAPI Cloud, cron via GitHub Actions |

## 🚀 Começando

### Pré-requisitos

- [uv](https://docs.astral.sh/uv/) e Python 3.12+
- Um Postgres (o plano grátis do Neon ou do Supabase serve)
- Uma chave do Vercel AI Gateway
- Uma instância da Green API com um número secundário do WhatsApp

### Rodando o `agent-api`

```bash
cd services/agent-api
cp ../../.env.example .env      # preencha as variáveis do agent-api
uv sync
uv run alembic upgrade head     # cria as tabelas
uv run fastapi dev              # Swagger em http://127.0.0.1:8000/docs
```

> **Windows:** o driver async do Postgres (psycopg) não funciona com o event loop padrão do uvicorn. Use `uv run python run_local.py` no lugar de `fastapi dev`. Em Linux, Mac e no deploy, `fastapi run` funciona normalmente.

### Rodando o `whatsapp-gateway`

```bash
cd services/whatsapp-gateway
uv sync
uv run fastapi dev --port 8001
```

### Variáveis de ambiente

Veja o [`.env.example`](.env.example). As principais:

| Serviço | Variáveis |
|---|---|
| agent-api | `AI_GATEWAY_API_KEY`, `DATABASE_URL`, `INTERNAL_API_KEY`, `GATEWAY_URL` |
| whatsapp-gateway | `GREEN_API_URL`, `GREEN_API_MEDIA_URL`, `GREEN_API_INSTANCE_ID`, `GREEN_API_TOKEN`, `GREEN_WEBHOOK_TOKEN`, `ALLOWED_CHAT_IDS`, `AGENT_API_URL`, `INTERNAL_API_KEY` |

Os nomes dos modelos também são variáveis (`MODEL_CONVERSATION`, `MODEL_STRUCTURED`, `MODEL_STT`, `MODEL_TTS`): trocar de modelo não exige mexer no código.

## 🧪 Testes e qualidade

Em cada serviço:

```bash
uv run pytest                                      # testes com LLM falso, sem rede
uv run mypy src                                    # tipagem estrita
uv run ruff check . && uv run ruff format --check .
```

## ☁️ Deploy

Guia completo, com o que já foi validado e o que só dá para validar com as suas contas, em [docs/deploy.md](docs/deploy.md). Resumo:

1. Em cada serviço: `uv run fastapi run` (simula produção) e depois `uv run fastapi deploy`.
2. Configure as variáveis de ambiente de cada app no FastAPI Cloud.
3. No console da Green API, aponte o webhook para `https://<gateway>/webhooks/green-api` e use o mesmo valor de `GREEN_WEBHOOK_TOKEN` no `webhookUrlToken`.
4. No GitHub, crie os secrets `AGENT_API_URL` e `INTERNAL_API_KEY` para os crons: missão diária ([`daily-mission.yml`](.github/workflows/daily-mission.yml)) e lembretes de estudo de hora em hora ([`study-reminders.yml`](.github/workflows/study-reminders.yml)).
5. Defina `GATEWAY_URL` no agent-api (as mensagens proativas passam pelo gateway).

## 🔒 Segurança e limites

- Toda rota interna exige `X-Internal-Key`; o webhook exige o token da Green API.
- **Allowlist:** o bot só responde (e só envia mensagem proativa) para chats autorizados.
- Segredos só por variáveis de ambiente. Tokens, `chatId` completo e áudio nunca vão para o log.
- A Green API **não é oficial**: o número do bot pode ser banido. Por isso o uso de um chip secundário e de volume baixo. Para abrir o projeto a outras pessoas, troque apenas o gateway pela API oficial do WhatsApp.
- **Qualidade por idioma:** as respostas dependem do modelo. Chinês e árabe (e a voz nesses idiomas) merecem uma revisão cuidadosa de um falante antes de você confiar nas correções.

## 🗺️ Roadmap

- [x] Multi-idioma (francês, espanhol, italiano, inglês, chinês, árabe), conversa com correção, onboarding, revisão espaçada, missão diária, progresso e voz
- [x] Trilha de alfabeto com imagens para chinês e árabe
- [x] Lembretes de estudo, quiz, macetes, níveis A1–B2, provas, criadores e exportação para Anki
- [ ] Importar baralhos do Anki (`.apkg`) e enquetes nativas do WhatsApp no quiz
- [ ] Reconhecer escrita à mão (o aluno manda a foto do que desenhou)
- [ ] Treino de tons do chinês e mais caracteres além dos 24 iniciais
- [ ] Compreensão auditiva nas provas
- [ ] Validação ponta a ponta com WhatsApp e Postgres reais
- [ ] Ajuste fino dos prompts de chinês e árabe com feedback de uso real
- [ ] RAG com frases do Tatoeba e definições do Wiktionary (pgvector)
- [ ] Avaliação de pronúncia
- [ ] Novo gateway (Telegram ou Discord)

## 📚 Documentação

| Documento | Conteúdo |
|---|---|
| [PLAN.md](PLAN.md) | Plano de execução original (escopo inicial: inglês) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Serviços, contratos HTTP e grafo |
| [AGENTS.md](AGENTS.md) | Regras para agentes de código |
| [CODE_STYLE.md](CODE_STYLE.md) | Padrões de código e tipagem |
| [docs/features.md](docs/features.md) | Especificação de cada funcionalidade |
| [docs/prompts.md](docs/prompts.md) | Catálogo e versões dos prompts |
| [docs/memorization.md](docs/memorization.md) | Técnicas de memorização usadas (e as que ficaram de fora) |
| [docs/decisions/](docs/decisions/) | ADRs (Green API, dois serviços, modelos, multi-idioma, alfabeto, hábito/quiz/provas) |

## 📄 Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).

<div align="center">

Feito por [Davi Alcanfor](https://github.com/DaviAlcanfor)

</div>
