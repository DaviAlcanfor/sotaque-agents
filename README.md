<div align="center">

<a href="https://davialcanfor.github.io/sotaque-site/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DaviAlcanfor/sotaque-design-system/main/brand/sotaque-logo-reverse.svg">
    <img src="https://raw.githubusercontent.com/DaviAlcanfor/sotaque-design-system/main/brand/sotaque-logo.svg" alt="Sotaque" width="260">
  </picture>
</a>

# sotaque-agents

**Tutoria: conversa, correção, voz e cartões, com Pydantic AI.**

![Python 3.12+](https://img.shields.io/badge/Python_3.12+-12372F?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-12372F?logo=fastapi&logoColor=white) ![Pydantic AI](https://img.shields.io/badge/Pydantic_AI-12372F?logo=pydantic&logoColor=white) ![mypy strict](https://img.shields.io/badge/mypy_strict-12372F) [![License MIT](https://img.shields.io/badge/License_MIT-F4B331)](LICENSE)

Parte do Sotaque, tutor de idiomas para brasileiros:<br>
[core-api](https://github.com/DaviAlcanfor/sotaque-core-api) · **agents** · [channels](https://github.com/DaviAlcanfor/sotaque-channels) · [app](https://github.com/DaviAlcanfor/sotaque-app) · [database](https://github.com/DaviAlcanfor/sotaque-database) · [design-system](https://github.com/DaviAlcanfor/sotaque-design-system) · [site](https://github.com/DaviAlcanfor/sotaque-site)

</div>

---

## Sobre

A tutoria do Sotaque. Você conversa no idioma que está aprendendo, recebe até 3 correções explicadas em português e cada erro vira cartão de revisão. Hoje atende o WhatsApp e o Telegram pelos gateways do [sotaque-channels](https://github.com/DaviAlcanfor/sotaque-channels); o app vai falar com o [sotaque-core-api](https://github.com/DaviAlcanfor/sotaque-core-api), que pede a tutoria daqui.

```text
Você     ▸ Hier, je vais à l'école

Camille  ▸ ✏️ Correções
           • "je vais" → "je suis allé"
             Para o passado, use o passé composé.

           Super ! Qu'est-ce que tu as fait à l'école ? 🏫
```

Também aceita nota de voz: transcreve, mostra o que entendeu, corrige e pode responder em áudio.

### Idiomas e tutores

| Idioma | Tutor | Escrita | Detalhe |
|---|---|---|---|
| Francês | Camille | Latina | Francês padrão com acentos corretos |
| Espanhol | Lucía | Latina | Espanhol latino-americano; alerta de falsos amigos |
| Italiano | Luca | Latina | Italiano padrão; alerta de falsos amigos |
| Inglês | Sam | Latina | Inglês cotidiano |
| Chinês (mandarim) | Lin | Outra | Simplificado (HSK 1–2) com pinyin e tons |
| Árabe (padrão moderno) | Layla | Outra | Escrita árabe com transliteração |

Idioma novo é uma entrada em [`domain/languages.py`](src/agent_api/domain/languages.py). Chinês e árabe têm a trilha `/alfabeto`: 3 símbolos por lição, em imagem (as 4 formas da letra árabe; a ordem dos traços do caractere chinês), e cada símbolo vira cartão com correção sem LLM ([ADR 0005](docs/decisions/0005-alphabet-learning.md)).

### Funcionalidades

| Grupo | Comandos e recursos |
|---|---|
| Conversa | Onboarding guiado; conversa com correção no seu nível (`/nivel`); voz de entrada e saída (`/voz`); criadores de conteúdo no idioma (`/criadores`, com busca na web) |
| Memorização | Revisão espaçada Leitner de 5 caixas (`/revisar`); quiz (`/quiz`); macetes para cartões com 3 erros; exportação para o Anki (`/anki`) |
| Hábito | Lembretes nos seus horários (`/lembretes`); missão diária (`/missao`); progresso e streak (`/progresso`) |
| Provas | Treino com nota estimada para TOEFL, IELTS, DELF, DELE, CILS e HSK (`/prova`, `/simulado`) |

Especificação de cada uma em [docs/features.md](docs/features.md).

## Como se encaixa

```text
channels (WhatsApp, Telegram) ──┐
                                ├──HTTP──► agents ──► Postgres
core-api (app)  ─ ─ ─ ─ ─ ─ ─ ─ ┘          • Pydantic AI (agentes em YAML, grafo do pydantic-graph)
                                           • STT e TTS pelo Vercel AI Gateway
```

Rotas e grafo do tutor em [ARCHITECTURE.md](ARCHITECTURE.md). A ligação com o core-api é a entrega 2 do [plano do core](https://github.com/DaviAlcanfor/sotaque-core-api/blob/main/docs/plans/core-api.md).

## Começando

Pré-requisitos: [uv](https://docs.astral.sh/uv/), Python 3.12+, um Postgres (o plano grátis do Neon serve) e uma chave do Vercel AI Gateway.

```sh
cp .env.example .env            # preencha a seção deste repositório
uv sync
uv run alembic upgrade head     # cria as tabelas
uv run fastapi dev              # Swagger em http://127.0.0.1:8000/docs
```

No Windows, o driver async do Postgres não funciona com o event loop padrão do uvicorn: use `uv run python run_local.py` no lugar de `fastapi dev`.

Para conversar de verdade, suba um gateway do [sotaque-channels](https://github.com/DaviAlcanfor/sotaque-channels) (o do Telegram é o mais rápido de testar).

## Configuração

| Variável | Para quê |
|---|---|
| `AI_GATEWAY_API_KEY` | Modelos, transcrição e voz |
| `DATABASE_URL` | Postgres |
| `INTERNAL_API_KEY` | Senha compartilhada com os gateways (header `X-Internal-Key`) |
| `GATEWAY_URL` | Gateway que entrega as mensagens proativas |
| `MODEL_CONVERSATION`, `MODEL_STRUCTURED`, `MODEL_STT`, `MODEL_TTS` | Trocar de modelo sem mexer no código |

## Testes e qualidade

```sh
uv run pytest                                        # sem rede: modelo falso (FunctionModel)
uv run mypy src
uv run ruff check . && uv run ruff format --check .
```

## Deploy

FastAPI Cloud (`uv run fastapi deploy`), com as variáveis em `fastapi cloud env set`. Os crons de missão diária e lembretes rodam no GitHub Actions ([`daily-mission.yml`](.github/workflows/daily-mission.yml), [`study-reminders.yml`](.github/workflows/study-reminders.yml)) e precisam dos secrets `AGENT_API_URL` e `INTERNAL_API_KEY`. Guia completo em [docs/deploy.md](docs/deploy.md).

### Segurança

- Rotas internas exigem `X-Internal-Key`; só os gateways falam com este serviço.
- Tokens, `chatId` completo e áudio nunca vão para o log.
- No WhatsApp, texto livre só até 24h depois da última mensagem do aluno; depois, só template aprovado ([ADR 0008](docs/decisions/0008-whatsapp-cloud-api.md)).
- As respostas dependem do modelo: chinês e árabe merecem revisão de um falante.

## Roadmap

- [x] Seis idiomas, conversa com correção, onboarding, revisão espaçada, missão diária, progresso e voz
- [x] Trilha de alfabeto com imagens para chinês e árabe
- [x] Lembretes, quiz, macetes, níveis A1–B2, provas, criadores e exportação para o Anki
- [x] Gateways do Telegram e do WhatsApp (Cloud API oficial)
- [ ] Rota de turno tipada para o core-api (app)
- [ ] Importar baralhos do Anki e enquetes nativas do WhatsApp no quiz
- [ ] Reconhecer escrita à mão e treinar os tons do chinês
- [ ] Compreensão auditiva nas provas e avaliação de pronúncia
- [ ] Validação ponta a ponta com WhatsApp e Postgres reais

## Documentação

| Documento | Conteúdo |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Rotas, contrato com os gateways e grafo do tutor |
| [AGENTS.md](AGENTS.md) | Regras para agentes de código |
| [CODE_STYLE.md](CODE_STYLE.md) | Padrões de código e tipagem |
| [docs/features.md](docs/features.md) | Especificação de cada funcionalidade |
| [docs/prompts.md](docs/prompts.md) | Agentes em YAML e versões dos prompts |
| [docs/memorization.md](docs/memorization.md) | Técnicas de memorização usadas e as que ficaram de fora |
| [docs/decisions/](docs/decisions/) | ADRs, de 0001 a 0009 |
| [PLAN.md](PLAN.md) | Plano original, só como histórico |

## Licença

Código sob a licença MIT ([LICENSE](LICENSE)). Avisos de terceiros em [NOTICE.md](NOTICE.md).

<div align="center">

Feito por [Davi Alcanfor](https://github.com/DaviAlcanfor)

</div>
