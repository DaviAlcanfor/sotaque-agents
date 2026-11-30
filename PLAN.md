# Idioma em Contexto: plano de execução inicial (WhatsApp via Green API)

> **Histórico.** Este plano descreve a primeira versão (Green API + LangGraph). Hoje o projeto usa Pydantic AI ([0007](docs/decisions/0007-pydantic-ai.md)) e a Cloud API da Meta ([0008](docs/decisions/0008-whatsapp-cloud-api.md)); o estado atual está em [ARCHITECTURE.md](ARCHITECTURE.md).

> Versão: 0.1 · Data: 20/11/2026 · Escopo: uso pessoal (1 aluno), inglês para brasileiros, A1–A2
>
> **Atualização:** o escopo passou a ser multi-idioma (francês, chinês, árabe e inglês). Este plano continua valendo para fases, infraestrutura e decisões; o que mudou está em [docs/decisions/0004-multi-language.md](docs/decisions/0004-multi-language.md). Os trechos de código abaixo mostram a versão só-inglês.

---

## 0. Resumo das decisões

| Tema | Decisão | Motivo |
|---|---|---|
| Canal | WhatsApp via **Green API** (plano Developer, grátis) | Uso pessoal; o plano grátis permite 1 instância e 3 chats |
| Número do bot | **Chip secundário**, nunca o seu número principal | A Green API não é oficial e o número pode ser banido |
| Arquitetura | **2 serviços FastAPI**: `agent-api` (expõe o LangGraph) e `whatsapp-gateway` (recebe o webhook da Green API e consome o `agent-api` por HTTP) | O núcleo fica agnóstico de canal. Telegram, Discord ou um app entram depois só como outro gateway |
| Orquestração | **LangGraph** com checkpointer Postgres (`thread_id = user_id`) | Memória da conversa persistente e grafo explícito por feature |
| LLM | Vercel AI Gateway (os créditos que você já tem). Padrão: **`openai/gpt-6-luna`** para conversa e **`anthropic/claude-haiku-5.5`** para saídas estruturadas | São os modelos de melhor custo-benefício do catálogo: US$ 0,10 por 1M de tokens de entrada e US$ 0,50 por 1M de saída |
| Voz | STT `openai/whisper-1` e TTS `openai/tts-1` pelo gateway | Barato e simples. O TTS deve sair em OGG/Opus para virar nota de voz |
| Banco | Postgres gerenciado (Neon ou Supabase, plano grátis) | O FastAPI Cloud hospeda a API, não o banco |
| Deploy | **FastAPI Cloud** (`fastapi deploy`), um app por serviço | É o deploy que você acha mais fácil |
| Qualidade | Python 3.12, `uv`, Pydantic v2, `mypy --strict`, `ruff`, `pytest` | Tipagem e type safety em tudo |

### Estimativa de custo (uso pessoal)

- **Texto:** uma rodada tem cerca de 3k tokens de entrada e 300 de saída, e faz 2 chamadas (correção + conversa). Isso dá cerca de US$ 0,0009 por rodada. Com 50 rodadas por dia, são uns **US$ 1,35 por mês**.
- **Voz:** um áudio de 20 s custa uns US$ 0,002 de STT, e uma resposta de 300 caracteres custa uns US$ 0,0045 de TTS. Com 20 rodadas de voz por dia, são uns **US$ 4 por mês**.
- Os créditos da Vercel aguentam bastante tempo. A voz é o que mais pesa, então deixe o áudio de resposta opcional (`/voz on|off`).

---

## 1. Visão geral da arquitetura

```
 Seu WhatsApp (número pessoal)
        │  mensagem de texto / nota de voz
        ▼
 WhatsApp (número do bot, chip secundário)
        │  sessão vinculada (QR code) na Green API
        ▼
 Green API ──webhook POST──►  whatsapp-gateway  (FastAPI Cloud app #1)
        ▲                     • valida o token do webhook
        │                     • allowlist: só aceita o seu chatId
        │                     • dedup por idMessage
        │                     • baixa o áudio (downloadUrl)
        │                     • chama o agent-api (HTTP + X-Internal-Key)
        │                     • devolve texto/áudio via sendMessage / sendFileByUpload
        │                              │
        │                              ▼
        │                     agent-api  (FastAPI Cloud app #2)
        │                     • /v1/conversations/{user_id}/messages
        │                     • /v1/conversations/{user_id}/audio
        │                     • LangGraph: router → onboarding | correção+conversa | revisão | missão
        │                     • STT/TTS/LLM via Vercel AI Gateway
        │                              │
        │                              ▼
        │                     Postgres (Neon/Supabase)
        │                     • checkpoints do LangGraph
        │                     • learners, review_cards, missions
        └──────────────────── resposta (texto e/ou OGG/Opus)
```

**Regra de ouro:** o `whatsapp-gateway` não tem lógica pedagógica. Ele só traduz entre o formato da Green API e o formato do `agent-api`. Toda regra de ensino mora no `agent-api`.

---

## 2. Estrutura de pastas

```
idioma-em-contexto/
├── AGENTS.md                      # instruções para agentes de código (Claude Code, Codex)
├── ARCHITECTURE.md                # arquitetura, fluxos, contratos entre serviços
├── CODE_STYLE.md                  # padrões de código e tipagem
├── README.md                      # como rodar, testar e fazer deploy
├── .env.example
├── docs/
│   ├── features.md                # especificação de cada feature (seção 6 deste plano)
│   ├── prompts.md                 # catálogo de prompts e versões
│   └── decisions/
│       ├── 0001-green-api.md      # ADR: por que Green API e quais riscos
│       ├── 0002-two-services.md   # ADR: agent-api separado do gateway
│       └── 0003-models.md         # ADR: escolha dos modelos custo-benefício
├── services/
│   ├── agent-api/
│   │   ├── pyproject.toml
│   │   ├── src/agent_api/
│   │   │   ├── __init__.py
│   │   │   ├── main.py            # FastAPI app + lifespan (checkpointer, grafo)
│   │   │   ├── config.py          # Settings (pydantic-settings)
│   │   │   ├── api/
│   │   │   │   ├── deps.py        # auth interna, injeção de repositório/grafo
│   │   │   │   └── routes/
│   │   │   │       ├── health.py
│   │   │   │       ├── conversations.py
│   │   │   │       ├── learners.py
│   │   │   │       └── internal.py   # /internal/missions/dispatch (cron)
│   │   │   ├── schemas/           # contratos HTTP (Pydantic)
│   │   │   │   ├── conversation.py
│   │   │   │   └── learner.py
│   │   │   ├── graph/
│   │   │   │   ├── state.py       # TutorState, TutorContext
│   │   │   │   ├── builder.py     # monta o StateGraph
│   │   │   │   ├── routing.py     # decide o próximo nó
│   │   │   │   └── nodes/
│   │   │   │       ├── onboarding.py
│   │   │   │       ├── correction.py
│   │   │   │       ├── conversation.py
│   │   │   │       ├── review.py
│   │   │   │       └── mission.py
│   │   │   ├── prompts/
│   │   │   │   ├── builder.py     # monta prompts com seções tipadas
│   │   │   │   ├── tutor.py
│   │   │   │   ├── correction.py
│   │   │   │   ├── onboarding.py
│   │   │   │   └── mission.py
│   │   │   ├── llm/
│   │   │   │   └── factory.py     # ChatOpenAI apontando para o AI Gateway
│   │   │   ├── audio/
│   │   │   │   ├── stt.py
│   │   │   │   └── tts.py
│   │   │   ├── domain/
│   │   │   │   ├── levels.py      # CEFR, interesses, enums
│   │   │   │   ├── srs.py         # revisão espaçada (Leitner)
│   │   │   │   └── models.py      # LearnerProfile, Mistake, ReviewCard
│   │   │   └── db/
│   │   │       ├── engine.py
│   │   │       ├── tables.py      # SQLAlchemy 2.0 (Mapped[...])
│   │   │       └── repository.py  # LearnerRepository (Protocol + impl)
│   │   └── tests/
│   │       ├── test_srs.py
│   │       ├── test_routing.py
│   │       └── test_conversations_api.py
│   └── whatsapp-gateway/
│       ├── pyproject.toml
│       ├── src/whatsapp_gateway/
│       │   ├── __init__.py
│       │   ├── main.py            # FastAPI app: POST /webhooks/green-api
│       │   ├── config.py
│       │   ├── greenapi/
│       │   │   ├── schemas.py     # modelos tipados do webhook
│       │   │   └── client.py      # sendMessage, sendFileByUpload, download
│       │   ├── agent_client.py    # cliente HTTP tipado do agent-api
│       │   ├── dedup.py           # idempotência por idMessage
│       │   └── handler.py         # orquestra: webhook → agent → resposta
│       └── tests/
│           ├── fixtures/          # JSONs reais de webhook (texto, áudio)
│           ├── test_schemas.py
│           └── test_handler.py
└── scripts/
    └── dispatch_missions.sh       # chamado pelo cron (GitHub Actions)
```

---

## 3. Documentos-base do repositório

### 3.1 `AGENTS.md`

```markdown
# AGENTS.md

## Projeto
Idioma em Contexto: tutor de inglês (A1–A2) para brasileiros, via WhatsApp.
Dois serviços: `services/agent-api` (LangGraph + FastAPI) e `services/whatsapp-gateway`
(webhook da Green API). Leia ARCHITECTURE.md antes de qualquer mudança estrutural.

## Regras obrigatórias
- Python 3.12, tipagem completa. `mypy --strict` e `ruff check` precisam passar.
- Nunca use `Any` sem comentário explicando o motivo. Prefira `TypedDict`, `Protocol`, `Literal`.
- Contratos HTTP são modelos Pydantic em `schemas/`. Não retorne `dict` cru em rotas.
- Lógica pedagógica só no `agent-api`. O gateway apenas traduz formatos.
- Prompts ficam em `agent_api/prompts/`, nunca inline em nós do grafo.
- Toda chamada de LLM passa por `llm/factory.py`. Não instancie clientes em outro lugar.
- Nomes de modelos vêm de `Settings`, nunca hardcoded.
- Segredos só via variáveis de ambiente. Nunca logue tokens, chatIds completos ou áudio.

## Comandos
- Instalar: `uv sync`
- Rodar local: `uv run fastapi dev`
- Testes: `uv run pytest`
- Tipos: `uv run mypy src`
- Lint: `uv run ruff check . && uv run ruff format --check .`
- Deploy: `uv run fastapi deploy` (dentro da pasta do serviço)

## Ao criar uma feature
1. Atualize `docs/features.md` com o comportamento esperado.
2. Crie/ajuste o nó em `graph/nodes/` e a rota em `graph/routing.py`.
3. Escreva teste com LLM falso (`GenericFakeChatModel`) antes de testar com modelo real.
4. Se mudar contrato HTTP, atualize os dois serviços no mesmo PR.

## Não faça
- Não adicione dependência sem justificar no PR.
- Não mande mensagem proativa para números fora da allowlist.
- Não acople o agent-api a qualquer detalhe da Green API.
```

### 3.2 `ARCHITECTURE.md` (esqueleto)

```markdown
# ARCHITECTURE.md

## 1. Contexto
Tutor de inglês para uso pessoal, entregue pelo WhatsApp. Canal não oficial (Green API).

## 2. Serviços
| Serviço | Responsabilidade | Deploy |
|---|---|---|
| agent-api | Grafo LangGraph, regras pedagógicas, STT/TTS, persistência | FastAPI Cloud |
| whatsapp-gateway | Webhook Green API, allowlist, dedup, envio de respostas | FastAPI Cloud |

## 3. Contrato agent-api (v1)
- POST /v1/conversations/{user_id}/messages   body: MessageIn      → AgentReply
- POST /v1/conversations/{user_id}/audio      multipart: file      → AgentReply
- GET  /v1/learners/{user_id}                                       → LearnerProfileOut
- PATCH /v1/learners/{user_id}/preferences    body: PreferencesIn  → LearnerProfileOut
- POST /internal/missions/dispatch            (cron)               → DispatchResult
Auth: header `X-Internal-Key` em todas as rotas, menos /health.

## 4. Grafo
START → route() → onboarding | correct → converse | review | mission → END
Estado persistido por thread_id = user_id (AsyncPostgresSaver).

## 5. Dados
learners, review_cards, missions, processed_messages (dedup) + tabelas do checkpointer.

## 6. Decisões
Ver docs/decisions/.

## 7. Riscos conhecidos
- Banimento do número do bot (canal não oficial) → chip secundário, volume baixo, só allowlist.
- Plano grátis da Green API: 3 chats → allowlist com o seu número.
- Webhook reenviado → dedup por idMessage.
```

### 3.3 `CODE_STYLE.md` (pontos principais)

- Funções com no máximo 3 parâmetros. Acima disso, use um `dataclass` ou modelo Pydantic.
- Sem números mágicos: crie constantes `Final` nomeadas (`MAX_AUDIO_SECONDS: Final = 120`).
- `dataclass(frozen=True, slots=True)` para valores de domínio e Pydantic para fronteiras (HTTP, LLM, webhook).
- `Protocol` para dependências trocáveis (repositório, STT, TTS), para testar sem rede.
- Docstrings curtas explicando o **porquê**, sem repetir o que o código já diz.
- Erros de domínio com exceções próprias (`LearnerNotFoundError`) mapeadas para HTTP em um lugar só.

---

## 4. Modelos e configuração

### 4.1 Tabela de modelos

| Uso | Modelo padrão | Alternativa | Observação |
|---|---|---|---|
| Conversa (resposta do tutor) | `openai/gpt-6-luna` | `anthropic/claude-haiku-5.5` | Texto livre, temperatura ~0,7 |
| Saída estruturada (correção, onboarding, missão) | `anthropic/claude-haiku-5.5` | `openai/gpt-6-luna` | Temperatura 0, `with_structured_output` |
| Transcrição (STT) | `openai/whisper-1` | `openai/gpt-4o-mini-transcribe` | Cerca de US$ 0,0001 por segundo de áudio |
| Fala (TTS) | `openai/tts-1` | `google/gemini-3.8-flash-lite-tts` | Cerca de US$ 15 por 1M de caracteres |

Todos os nomes ficam em variáveis de ambiente. Trocar de modelo não deve exigir mudança de código.

### 4.2 `config.py` (agent-api)

```python
from functools import lru_cache
from typing import Final

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

AI_GATEWAY_DEFAULT_URL: Final = "https://ai-gateway.vercel.sh/v1"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ai_gateway_api_key: SecretStr
    ai_gateway_base_url: str = AI_GATEWAY_DEFAULT_URL

    model_conversation: str = "openai/gpt-6-luna"
    model_structured: str = "anthropic/claude-haiku-5.5"
    model_stt: str = "openai/whisper-1"
    model_tts: str = "openai/tts-1"
    tts_voice: str = "alloy"

    database_url: SecretStr          # postgresql://... (Neon/Supabase)
    internal_api_key: SecretStr      # compartilhada com o gateway


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # valores vêm do ambiente
```

### 4.3 `llm/factory.py`

```python
from typing import Literal

from langchain_openai import ChatOpenAI

from agent_api.config import get_settings

ModelRole = Literal["conversation", "structured"]

_TEMPERATURE_BY_ROLE: dict[ModelRole, float] = {
    "conversation": 0.7,
    "structured": 0.0,
}


def build_chat_model(role: ModelRole) -> ChatOpenAI:
    """Único ponto de criação de LLM. Usa o endpoint compatível com OpenAI do AI Gateway."""
    settings = get_settings()
    model = settings.model_conversation if role == "conversation" else settings.model_structured
    return ChatOpenAI(
        model=model,
        api_key=settings.ai_gateway_api_key,
        base_url=settings.ai_gateway_base_url,
        temperature=_TEMPERATURE_BY_ROLE[role],
        timeout=30,
        max_retries=2,
    )
```

> **Validar na fase 1:** se `with_structured_output` funciona com Claude Haiku pelo endpoint compatível com OpenAI do gateway. Se `method="json_schema"` falhar, use `method="function_calling"`.

---

## 5. Domínio e contratos

### 5.1 `domain/levels.py` e `domain/models.py`

```python
# domain/levels.py
from enum import StrEnum


class CefrLevel(StrEnum):
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"


class Interest(StrEnum):
    SCHOOL = "school"
    GAMES = "games"
    MUSIC = "music"
    SERIES = "series"
    TRAVEL = "travel"
    WORK = "work"
    TECH = "tech"
```

```python
# domain/models.py
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from agent_api.domain.levels import CefrLevel, Interest

MistakeCategory = Literal["grammar", "vocabulary", "spelling", "word_order", "pronunciation"]


class LearnerProfile(BaseModel):
    user_id: str
    display_name: str
    level: CefrLevel = CefrLevel.A1
    interests: list[Interest] = Field(default_factory=list)
    onboarded: bool = False
    voice_replies: bool = False
    streak_days: int = 0


class Mistake(BaseModel):
    original: str = Field(description="Trecho exato que o aluno escreveu/falou")
    corrected: str = Field(description="Versão correta do trecho")
    category: MistakeCategory
    explanation_pt: str = Field(description="Explicação curta em português, 1 frase")


class CorrectionResult(BaseModel):
    has_mistakes: bool
    mistakes: list[Mistake] = Field(default_factory=list, max_length=3)
    natural_version: str | None = Field(
        default=None, description="Como um nativo diria, se diferente do corrigido"
    )


class ReviewCard(BaseModel):
    card_id: int | None = None
    user_id: str
    front: str          # ex.: "I ___ to school yesterday (go)"
    back: str           # ex.: "went"
    box: int = 1
    due_at: datetime
```

### 5.2 `schemas/conversation.py` (contrato HTTP)

```python
from pydantic import BaseModel, Field


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    display_name: str | None = None


class CorrectionOut(BaseModel):
    original: str
    corrected: str
    explanation_pt: str


class AgentReply(BaseModel):
    text: str
    corrections: list[CorrectionOut] = Field(default_factory=list)
    transcript: str | None = None          # preenchido quando a entrada foi áudio
    audio_ogg_b64: str | None = None       # nota de voz OGG/Opus, se o aluno ativou /voz
```

---

## 6. Features: como cada uma fica em código e no WhatsApp

### 6.1 Onboarding

**Comportamento:** na primeira mensagem, o bot se apresenta e pergunta o nome, o nível (ou faz 3 perguntas curtas de nivelamento) e os interesses. Termina quando o perfil está completo.

**Grafo:** `route()` manda para `onboarding` enquanto `learner.onboarded == False`. O nó usa saída estruturada para extrair os campos da conversa.

```python
# graph/nodes/onboarding.py
from pydantic import BaseModel, Field
from langchain_core.messages import AIMessage, SystemMessage
from langgraph.runtime import Runtime

from agent_api.domain.levels import CefrLevel, Interest
from agent_api.graph.state import TutorContext, TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.onboarding import build_onboarding_prompt


class OnboardingStep(BaseModel):
    reply_pt: str = Field(description="Próxima mensagem para o aluno, em português")
    display_name: str | None = None
    level: CefrLevel | None = None
    interests: list[Interest] = Field(default_factory=list)
    is_complete: bool


async def onboarding_node(state: TutorState, runtime: Runtime[TutorContext]) -> dict[str, object]:
    llm = build_chat_model("structured").with_structured_output(OnboardingStep)
    prompt = SystemMessage(build_onboarding_prompt(state["learner"]))
    step = await llm.ainvoke([prompt, *state["messages"]])
    assert isinstance(step, OnboardingStep)

    updated = state["learner"].model_copy(
        update={
            "display_name": step.display_name or state["learner"].display_name,
            "level": step.level or state["learner"].level,
            "interests": step.interests or state["learner"].interests,
            "onboarded": step.is_complete,
        }
    )
    await runtime.context.repository.save_profile(updated)
    return {"learner": updated, "messages": [AIMessage(step.reply_pt)], "reply": step.reply_pt}
```

**No WhatsApp:** só texto. O gateway não sabe que é onboarding, apenas repassa a mensagem.

### 6.2 Conversa contextualizada + correção

**Comportamento:** o aluno escreve em inglês. O bot primeiro corrige (até 3 erros, com explicação curta em português) e depois continua a conversa em inglês simples, dentro dos interesses do aluno, terminando com uma pergunta.

**Grafo:** `correct` → `converse`. A correção é um nó separado para (1) usar um modelo estruturado barato, (2) salvar os erros como cartões de revisão e (3) poder ser testada isoladamente.

```python
# graph/nodes/correction.py
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime

from agent_api.domain.models import CorrectionResult
from agent_api.domain.srs import cards_from_mistakes
from agent_api.graph.state import TutorContext, TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.correction import build_correction_prompt


async def correction_node(state: TutorState, runtime: Runtime[TutorContext]) -> dict[str, object]:
    last = state["messages"][-1]
    if not isinstance(last, HumanMessage):
        return {"correction": None}

    llm = build_chat_model("structured").with_structured_output(CorrectionResult)
    result = await llm.ainvoke(
        [SystemMessage(build_correction_prompt(state["learner"])), last]
    )
    assert isinstance(result, CorrectionResult)

    if result.has_mistakes:
        cards = cards_from_mistakes(state["learner"].user_id, result.mistakes, runtime.context.now)
        await runtime.context.repository.add_cards(cards)
    return {"correction": result}
```

```python
# graph/nodes/conversation.py
from langchain_core.messages import AIMessage, SystemMessage

from agent_api.graph.state import TutorState
from agent_api.llm.factory import build_chat_model
from agent_api.prompts.tutor import build_tutor_prompt

HISTORY_WINDOW = 20  # últimas mensagens enviadas ao modelo (controle de custo)


async def conversation_node(state: TutorState) -> dict[str, object]:
    llm = build_chat_model("conversation")
    system = SystemMessage(build_tutor_prompt(state["learner"], state.get("correction")))
    response = await llm.ainvoke([system, *state["messages"][-HISTORY_WINDOW:]])
    text = str(response.content)
    return {"messages": [AIMessage(text)], "reply": text}
```

**No WhatsApp:** a resposta vai em uma única mensagem, com a correção em bloco curto no topo e a conversa embaixo.

```
✏️ *Correções*
• "I go to school yesterday" → "I *went* to school yesterday"
  _Passado de "go" é "went"._

Nice! What did you do at school yesterday? 🏫
```

A formatação (negrito `*`, itálico `_`) é feita no **gateway**, porque é específica do WhatsApp. O `agent-api` devolve `corrections` estruturadas.

### 6.3 Revisão espaçada (`/revisar`)

**Comportamento:** cada erro corrigido vira um cartão. O comando `/revisar` traz o próximo cartão vencido. O aluno responde, o bot avalia e reagenda.

**Algoritmo:** Leitner com 5 caixas, determinístico, sem LLM para agendar.

```python
# domain/srs.py
from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Final

from agent_api.domain.models import Mistake, ReviewCard

FIRST_BOX: Final = 1
LAST_BOX: Final = 5
BOX_INTERVALS: Final[dict[int, timedelta]] = {
    1: timedelta(days=1),
    2: timedelta(days=2),
    3: timedelta(days=4),
    4: timedelta(days=7),
    5: timedelta(days=15),
}


def schedule_next(card: ReviewCard, *, correct: bool, now: datetime) -> ReviewCard:
    """Acertou sobe uma caixa; errou volta para a primeira."""
    box = min(card.box + 1, LAST_BOX) if correct else FIRST_BOX
    return card.model_copy(update={"box": box, "due_at": now + BOX_INTERVALS[box]})


def cards_from_mistakes(user_id: str, mistakes: Sequence[Mistake], now: datetime) -> list[ReviewCard]:
    return [
        ReviewCard(
            user_id=user_id,
            front=f'Corrija: "{m.original}"',
            back=m.corrected,
            due_at=now + BOX_INTERVALS[FIRST_BOX],
        )
        for m in mistakes
    ]
```

**Grafo:** o nó `review` tem dois modos. Se não há cartão pendente na thread, busca o próximo vencido e pergunta. Se há, avalia a resposta (comparação normalizada primeiro e LLM estruturado só se for ambíguo), reagenda e mostra o próximo. O cartão em andamento fica no estado (`pending_card_id`).

**No WhatsApp:** comando de texto `/revisar`. Se não houver cartões: "Nada para revisar hoje 🎉".

### 6.4 Missão diária

**Comportamento:** todo dia, num horário fixo, o bot manda uma missão curta ligada aos interesses (ex.: "Descreva seu jogo favorito em 3 frases"). Responder conta para o streak.

**Código:** um nó `mission` gera a missão com saída estruturada (`Mission(title, task_en, hint_pt, target_words: list[str])`) e grava em `missions`. O disparo é feito pela rota `POST /internal/missions/dispatch`, chamada por um cron externo.

```yaml
# .github/workflows/daily-mission.yml
on:
  schedule:
    - cron: "0 11 * * *"   # 08:00 em São Paulo (UTC-3)
jobs:
  dispatch:
    runs-on: ubuntu-latest
    steps:
      - run: |
          curl -fsS -X POST "$AGENT_API_URL/internal/missions/dispatch" \
            -H "X-Internal-Key: $INTERNAL_API_KEY"
        env:
          AGENT_API_URL: ${{ secrets.AGENT_API_URL }}
          INTERNAL_API_KEY: ${{ secrets.INTERNAL_API_KEY }}
```

**No WhatsApp:** esta é a única mensagem **proativa**. Por isso o `agent-api` não envia nada direto: o dispatch chama o gateway (`POST /outbound`) e ele envia com `sendMessage`, **só** para números da allowlist. Como o canal não é oficial, não há janela de 24h nem template, mas mensagem proativa aumenta o risco de ban se o volume crescer.

### 6.5 Roadmap básico (`/progresso`)

**Comportamento:** mostra o nível, o streak, os erros mais frequentes por categoria e o próximo objetivo (ex.: "dominar passado simples").

**Código:** é só consulta SQL agregada em `review_cards` (contagem por categoria) mais o perfil. Não precisa de LLM e nem passa pelo grafo: é uma rota `GET /v1/learners/{user_id}/progress` e o gateway formata.

### 6.6 Conversa por voz (entrada)

**Comportamento:** você manda uma nota de voz em inglês. O bot transcreve, mostra o que entendeu, corrige e responde.

**Fluxo:**
1. O gateway recebe o webhook com `typeMessage = audioMessage` e baixa `fileMessageData.downloadUrl`.
2. O gateway faz `POST /v1/conversations/{user_id}/audio` (multipart) no agent-api.
3. O agent-api transcreve (STT), injeta o texto como `HumanMessage` e roda o mesmo grafo.
4. A resposta volta com `transcript` preenchido.

```python
# audio/stt.py
from typing import Final, Protocol

import httpx

from agent_api.config import get_settings

MAX_AUDIO_BYTES: Final = 10 * 1024 * 1024


class SpeechToText(Protocol):
    async def transcribe(self, audio: bytes, filename: str) -> str: ...


class GatewayWhisper:
    """STT pelo AI Gateway (formato /audio/transcriptions compatível com OpenAI)."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def transcribe(self, audio: bytes, filename: str) -> str:
        if len(audio) > MAX_AUDIO_BYTES:
            raise ValueError("Áudio grande demais")
        settings = get_settings()
        response = await self._client.post(
            f"{settings.ai_gateway_base_url}/audio/transcriptions",
            headers={"Authorization": f"Bearer {settings.ai_gateway_api_key.get_secret_value()}"},
            data={"model": settings.model_stt, "language": "en"},
            files={"file": (filename, audio)},
            timeout=60,
        )
        response.raise_for_status()
        return str(response.json()["text"]).strip()
```

> **Validar na fase 5:** se o AI Gateway expõe `/audio/transcriptions` no formato OpenAI para Python. A documentação dele mostra voz pelo AI SDK (TypeScript e Python beta). Se não expuser, troque a implementação por Groq Whisper (`https://api.groq.com/openai/v1/audio/transcriptions`, plano grátis). Como existe o `Protocol`, nada mais muda.

### 6.7 Conversa por voz (saída)

**Comportamento:** com `/voz on`, a resposta em inglês também chega como nota de voz. A correção continua em texto.

```python
# audio/tts.py
import base64
from typing import Protocol

import httpx

from agent_api.config import get_settings


class TextToSpeech(Protocol):
    async def synthesize_ogg_b64(self, text: str) -> str: ...


class GatewayTts:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def synthesize_ogg_b64(self, text: str) -> str:
        settings = get_settings()
        response = await self._client.post(
            f"{settings.ai_gateway_base_url}/audio/speech",
            headers={"Authorization": f"Bearer {settings.ai_gateway_api_key.get_secret_value()}"},
            json={
                "model": settings.model_tts,
                "voice": settings.tts_voice,
                "input": text,
                "response_format": "opus",  # OGG/Opus: formato de nota de voz do WhatsApp
            },
            timeout=60,
        )
        response.raise_for_status()
        return base64.b64encode(response.content).decode()
```

**No WhatsApp:** o gateway decodifica o base64 e envia com `sendFileByUpload` como `reply.ogg`. A Green API aceita OGG **somente com codec Opus**.

> **Validar na fase 6:** (1) se o gateway respeita `response_format: "opus"`. Se não, converta com `ffmpeg -c:a libopus`, e confira se o ffmpeg existe no FastAPI Cloud. (2) Se `sendFileByUpload` com OGG/Opus aparece como **bolha de voz** ou como arquivo de áudio comum. Se aparecer como arquivo, procure na doc da Green API um método específico de voz.

---

## 7. O grafo LangGraph

### 7.1 Estado e contexto

```python
# graph/state.py
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal, NotRequired, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from agent_api.db.repository import LearnerRepository
from agent_api.domain.models import CorrectionResult, LearnerProfile

Command = Literal["review", "mission", "none"]


class TutorState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    learner: LearnerProfile
    command: NotRequired[Command]
    correction: NotRequired[CorrectionResult | None]
    pending_card_id: NotRequired[int | None]
    reply: NotRequired[str]


@dataclass(frozen=True, slots=True)
class TutorContext:
    """Dependências por execução (não persistidas no checkpoint)."""
    repository: LearnerRepository
    now: datetime
```

### 7.2 Roteamento

```python
# graph/routing.py
from typing import Literal

from agent_api.graph.state import TutorState

Route = Literal["onboarding", "review", "mission", "correct"]


def route(state: TutorState) -> Route:
    """Roteamento determinístico: barato, previsível e testável sem LLM."""
    if not state["learner"].onboarded:
        return "onboarding"
    if state.get("pending_card_id") is not None or state.get("command") == "review":
        return "review"
    if state.get("command") == "mission":
        return "mission"
    return "correct"
```

### 7.3 Builder

```python
# graph/builder.py
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agent_api.graph.nodes.conversation import conversation_node
from agent_api.graph.nodes.correction import correction_node
from agent_api.graph.nodes.mission import mission_node
from agent_api.graph.nodes.onboarding import onboarding_node
from agent_api.graph.nodes.review import review_node
from agent_api.graph.routing import route
from agent_api.graph.state import TutorContext, TutorState


def build_graph(checkpointer: BaseCheckpointSaver[str]) -> CompiledStateGraph:
    graph = StateGraph(TutorState, context_schema=TutorContext)
    graph.add_node("onboarding", onboarding_node)
    graph.add_node("correct", correction_node)
    graph.add_node("converse", conversation_node)
    graph.add_node("review", review_node)
    graph.add_node("mission", mission_node)

    graph.add_conditional_edges(START, route)
    graph.add_edge("correct", "converse")
    for terminal in ("onboarding", "converse", "review", "mission"):
        graph.add_edge(terminal, END)

    return graph.compile(checkpointer=checkpointer)
```

### 7.4 Exposição via FastAPI

```python
# main.py
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from agent_api.api.routes import conversations, health, internal, learners
from agent_api.config import get_settings
from agent_api.graph.builder import build_graph


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    async with (
        AsyncPostgresSaver.from_conn_string(settings.database_url.get_secret_value()) as saver,
        httpx.AsyncClient() as http,
    ):
        await saver.setup()
        app.state.graph = build_graph(saver)
        app.state.http = http
        yield


app = FastAPI(title="Idioma em Contexto — Agent API", version="0.1.0", lifespan=lifespan)
app.include_router(health.router)
app.include_router(conversations.router, prefix="/v1")
app.include_router(learners.router, prefix="/v1")
app.include_router(internal.router, prefix="/internal")
```

```python
# api/deps.py
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from langgraph.graph.state import CompiledStateGraph

from agent_api.config import get_settings


async def require_internal_key(x_internal_key: Annotated[str, Header()]) -> None:
    expected = get_settings().internal_api_key.get_secret_value()
    if x_internal_key != expected:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid internal key")


def get_graph(request: Request) -> CompiledStateGraph:
    graph: CompiledStateGraph = request.app.state.graph
    return graph


GraphDep = Annotated[CompiledStateGraph, Depends(get_graph)]
```

```python
# api/routes/conversations.py
from datetime import UTC, datetime
from typing import Annotated, Final

from fastapi import APIRouter, Depends, UploadFile
from langchain_core.messages import HumanMessage

from agent_api.api.deps import GraphDep, RepositoryDep, SttDep, TtsDep, require_internal_key
from agent_api.graph.state import Command, TutorContext
from agent_api.schemas.conversation import AgentReply, CorrectionOut, MessageIn

router = APIRouter(tags=["conversations"], dependencies=[Depends(require_internal_key)])

COMMANDS: Final[dict[str, Command]] = {"/revisar": "review", "/missao": "mission"}


async def _run_turn(user_id: str, text: str, deps: "TurnDeps") -> AgentReply:
    learner = await deps.repository.get_or_create(user_id)
    command = COMMANDS.get(text.strip().lower(), "none")
    result = await deps.graph.ainvoke(
        {"messages": [HumanMessage(text)], "learner": learner, "command": command},
        config={"configurable": {"thread_id": user_id}},
        context=TutorContext(repository=deps.repository, now=datetime.now(UTC)),
    )
    correction = result.get("correction")
    reply_text: str = result["reply"]
    audio = await deps.tts.synthesize_ogg_b64(reply_text) if learner.voice_replies else None
    return AgentReply(
        text=reply_text,
        corrections=[
            CorrectionOut(original=m.original, corrected=m.corrected, explanation_pt=m.explanation_pt)
            for m in (correction.mistakes if correction else [])
        ],
        audio_ogg_b64=audio,
    )


@router.post("/conversations/{user_id}/messages", response_model=AgentReply)
async def post_message(user_id: str, body: MessageIn, deps: Annotated["TurnDeps", Depends()]) -> AgentReply:
    return await _run_turn(user_id, body.text, deps)


@router.post("/conversations/{user_id}/audio", response_model=AgentReply)
async def post_audio(
    user_id: str, file: UploadFile, deps: Annotated["TurnDeps", Depends()], stt: SttDep
) -> AgentReply:
    transcript = await stt.transcribe(await file.read(), file.filename or "audio.ogg")
    reply = await _run_turn(user_id, transcript, deps)
    return reply.model_copy(update={"transcript": transcript})
```

> `TurnDeps` é uma classe simples em `deps.py` que agrupa `graph`, `repository` e `tts` via `Depends`. Assim as rotas respeitam o limite de 3 parâmetros.
>
> **Concorrência:** duas mensagens seguidas na mesma `thread_id` podem rodar juntas. No início, serialize por usuário com um `asyncio.Lock` por `user_id`. Isso basta para uma instância.

---

## 8. Prompts

Todos os prompts seguem a mesma estrutura de seções, montada por um builder tipado. Isso deixa os prompts versionáveis, testáveis e fáceis de comparar.

### 8.1 Builder

```python
# prompts/builder.py
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class PromptSpec:
    role: str
    context: str
    rules: list[str]
    output_format: str
    examples: list[str] = field(default_factory=list)

    def render(self) -> str:
        rules = "\n".join(f"- {r}" for r in self.rules)
        examples = "\n\n".join(self.examples)
        parts = [
            f"<role>\n{self.role}\n</role>",
            f"<context>\n{self.context}\n</context>",
            f"<rules>\n{rules}\n</rules>",
            f"<output_format>\n{self.output_format}\n</output_format>",
        ]
        if examples:
            parts.append(f"<examples>\n{examples}\n</examples>")
        return "\n\n".join(parts)
```

### 8.2 Tutor (conversa)

```python
# prompts/tutor.py
from agent_api.domain.models import CorrectionResult, LearnerProfile
from agent_api.prompts.builder import PromptSpec

TUTOR_PROMPT_VERSION = "tutor-v1"


def build_tutor_prompt(learner: LearnerProfile, correction: CorrectionResult | None) -> str:
    corrected_note = (
        "The learner's last message had mistakes that were already corrected separately. "
        "Do NOT correct them again; just continue the conversation naturally."
        if correction and correction.has_mistakes
        else "The learner's last message had no relevant mistakes."
    )
    return PromptSpec(
        role=(
            "You are Sam, a friendly English conversation partner for a Brazilian learner. "
            "You talk over WhatsApp, so messages are short and casual."
        ),
        context=(
            f"Learner name: {learner.display_name}\n"
            f"CEFR level: {learner.level.value}\n"
            f"Interests: {', '.join(i.value for i in learner.interests) or 'unknown'}\n"
            f"{corrected_note}"
        ),
        rules=[
            "Write only in English, using vocabulary and grammar appropriate for the CEFR level.",
            "For A1: short sentences (max 12 words), present simple, very common words.",
            "Keep each reply to 1-3 sentences, then end with ONE question that keeps the talk going.",
            "Bring topics from the learner's interests when the conversation stalls.",
            "If the learner writes in Portuguese, answer in simple English and gently invite them to try in English.",
            "If the learner asks what a word means, explain it in English with an example; add the Portuguese translation in parentheses only for A1.",
            "Never correct grammar here; corrections are handled by another step.",
            "Do not use markdown headers or lists; at most one emoji.",
            "Never claim to be human. If asked, say you are an AI practice partner.",
        ],
        output_format="Plain text, 1-3 short sentences ending with a question.",
        examples=[
            "Learner: I like play games.\nSam: Cool! What game do you play the most?",
        ],
    ).render()
```

### 8.3 Correção

```python
# prompts/correction.py
from agent_api.domain.models import LearnerProfile
from agent_api.prompts.builder import PromptSpec

CORRECTION_PROMPT_VERSION = "correction-v1"


def build_correction_prompt(learner: LearnerProfile) -> str:
    return PromptSpec(
        role="You are a precise English teacher who corrects learner messages for Brazilian students.",
        context=f"Learner CEFR level: {learner.level.value}.",
        rules=[
            "Analyze ONLY the learner's last message.",
            "Report at most 3 mistakes, the most important first (grammar > word order > vocabulary > spelling).",
            "Ignore capitalization, missing final punctuation and informal chat style (e.g. 'u', 'lol').",
            "Do not flag correct sentences that are just simple. Simple is fine for this level.",
            "explanation_pt: one short sentence in Brazilian Portuguese, no jargon for A1/A2.",
            "If the message is in Portuguese or has no English to correct, return has_mistakes=false.",
            "natural_version: only if a native speaker would phrase the whole message clearly differently.",
        ],
        output_format="Return the structured object CorrectionResult. No extra text.",
        examples=[
            'Input: "I go to school yesterday"\n'
            'Output: has_mistakes=true, mistakes=[{original: "I go", corrected: "I went", '
            'category: "grammar", explanation_pt: "Para falar do passado, \'go\' vira \'went\'."}]',
        ],
    ).render()
```

### 8.4 Onboarding

```python
# prompts/onboarding.py
from agent_api.domain.levels import Interest
from agent_api.domain.models import LearnerProfile
from agent_api.prompts.builder import PromptSpec


def build_onboarding_prompt(learner: LearnerProfile) -> str:
    interests = ", ".join(i.value for i in Interest)
    return PromptSpec(
        role="Você é o assistente de boas-vindas de um tutor de inglês no WhatsApp.",
        context=(
            f"Dados já coletados: nome={learner.display_name or 'desconhecido'}, "
            f"nível={learner.level.value}, interesses={[i.value for i in learner.interests]}.\n"
            f"Interesses válidos: {interests}."
        ),
        rules=[
            "Fale em português, de forma curta e amigável.",
            "Colete, nesta ordem: nome, nível (A1/A2 ou faça até 3 perguntas simples em inglês para estimar), interesses.",
            "Faça UMA pergunta por mensagem.",
            "Mapeie interesses livres para a lista válida (ex.: 'Valorant' → games).",
            "Marque is_complete=true só quando nome, nível e pelo menos 1 interesse estiverem definidos.",
            "Ao completar, explique em 2 linhas os comandos: /revisar, /missao, /progresso, /voz on|off.",
        ],
        output_format="Retorne o objeto estruturado OnboardingStep.",
    ).render()
```

### 8.5 Boas práticas para prompts

- Cada prompt tem uma constante `*_PROMPT_VERSION`, registrada no log de cada chamada, para comparar versões.
- Regras afirmativas e verificáveis ("no máximo 3 erros") funcionam melhor que pedidos vagos ("seja conciso").
- Saída estruturada sempre via Pydantic, sem `json.loads` em texto livre.
- Crie um teste de regressão por prompt com 5–10 frases típicas de A1 em `tests/prompts/` e rode manualmente com o modelo real a cada mudança.

---

## 9. WhatsApp gateway (Green API)

### 9.1 Modelos tipados do webhook

Campos conforme a documentação da Green API: `typeWebhook = incomingMessageReceived`, `messageData.typeMessage` (`textMessage`, `extendedTextMessage`, `audioMessage`...) e `fileMessageData.downloadUrl` para mídia.

```python
# greenapi/schemas.py
from typing import Literal

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class _GreenModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore")


class InstanceData(_GreenModel):
    id_instance: int
    wid: str


class SenderData(_GreenModel):
    chat_id: str
    sender: str
    sender_name: str = ""


class TextMessageData(_GreenModel):
    text_message: str


class ExtendedTextMessageData(_GreenModel):
    text: str


class FileMessageData(_GreenModel):
    download_url: str
    mime_type: str | None = None
    file_name: str | None = None


class MessageData(_GreenModel):
    type_message: str
    text_message_data: TextMessageData | None = None
    extended_text_message_data: ExtendedTextMessageData | None = None
    file_message_data: FileMessageData | None = None

    def text(self) -> str | None:
        if self.text_message_data:
            return self.text_message_data.text_message
        if self.extended_text_message_data:
            return self.extended_text_message_data.text
        return None


class GreenWebhook(_GreenModel):
    type_webhook: str
    id_message: str | None = None
    instance_data: InstanceData | None = None
    sender_data: SenderData | None = None
    message_data: MessageData | None = None


IncomingKind = Literal["text", "audio", "unsupported"]


def classify(webhook: GreenWebhook) -> IncomingKind:
    if webhook.type_webhook != "incomingMessageReceived" or webhook.message_data is None:
        return "unsupported"
    if webhook.message_data.type_message == "audioMessage":
        return "audio"
    return "text" if webhook.message_data.text() else "unsupported"
```

### 9.2 Cliente Green API (httpx assíncrono)

Uso o `httpx` em vez do SDK oficial (`whatsapp-api-client-python`), porque o SDK é síncrono e bloquearia o event loop do FastAPI.

```python
# greenapi/client.py
import base64

import httpx

from whatsapp_gateway.config import Settings


class GreenApiClient:
    def __init__(self, http: httpx.AsyncClient, settings: Settings) -> None:
        self._http = http
        self._s = settings

    def _url(self, base: str, method: str) -> str:
        token = self._s.green_api_token.get_secret_value()
        return f"{base}/waInstance{self._s.green_api_instance_id}/{method}/{token}"

    async def send_text(self, chat_id: str, text: str) -> None:
        response = await self._http.post(
            self._url(self._s.green_api_url, "sendMessage"),
            json={"chatId": chat_id, "message": text},
            timeout=15,
        )
        response.raise_for_status()

    async def send_voice(self, chat_id: str, audio_ogg_b64: str) -> None:
        response = await self._http.post(
            self._url(self._s.green_api_media_url, "sendFileByUpload"),
            data={"chatId": chat_id},
            files={"file": ("reply.ogg", base64.b64decode(audio_ogg_b64), "audio/ogg")},
            timeout=30,
        )
        response.raise_for_status()

    async def download(self, url: str) -> bytes:
        response = await self._http.get(url, timeout=30)
        response.raise_for_status()
        return response.content
```

### 9.3 Handler e rota do webhook

```python
# handler.py
from whatsapp_gateway.agent_client import AgentClient, AgentReply
from whatsapp_gateway.greenapi.client import GreenApiClient
from whatsapp_gateway.greenapi.schemas import GreenWebhook, classify


def format_reply(reply: AgentReply) -> str:
    """Formatação específica do WhatsApp (negrito/itálico)."""
    blocks: list[str] = []
    if reply.transcript:
        blocks.append(f"🎧 _Entendi:_ {reply.transcript}")
    if reply.corrections:
        lines = [f'• "{c.original}" → "*{c.corrected}*"\n  _{c.explanation_pt}_' for c in reply.corrections]
        blocks.append("✏️ *Correções*\n" + "\n".join(lines))
    blocks.append(reply.text)
    return "\n\n".join(blocks)


class WebhookHandler:
    def __init__(self, green: GreenApiClient, agent: AgentClient) -> None:
        self._green = green
        self._agent = agent

    async def handle(self, webhook: GreenWebhook) -> None:
        assert webhook.sender_data and webhook.message_data
        chat_id = webhook.sender_data.chat_id
        user_id = chat_id.removesuffix("@c.us")

        match classify(webhook):
            case "text":
                text = webhook.message_data.text() or ""
                reply = await self._agent.send_text(user_id, text)
            case "audio":
                assert webhook.message_data.file_message_data
                audio = await self._green.download(webhook.message_data.file_message_data.download_url)
                reply = await self._agent.send_audio(user_id, audio)
            case "unsupported":
                return

        await self._green.send_text(chat_id, format_reply(reply))
        if reply.audio_ogg_b64:
            await self._green.send_voice(chat_id, reply.audio_ogg_b64)
```

```python
# main.py
from typing import Annotated

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request, status

from whatsapp_gateway.config import get_settings
from whatsapp_gateway.greenapi.schemas import GreenWebhook

app = FastAPI(title="Idioma em Contexto — WhatsApp Gateway", version="0.1.0")
# lifespan omitido: cria httpx.AsyncClient, GreenApiClient, AgentClient, Deduplicator e WebhookHandler


@app.post("/webhooks/green-api", status_code=status.HTTP_200_OK)
async def green_api_webhook(
    webhook: GreenWebhook,
    request: Request,
    background: BackgroundTasks,
    authorization: Annotated[str | None, Header()] = None,
) -> dict[str, str]:
    settings = get_settings()
    if authorization != f"Bearer {settings.green_webhook_token.get_secret_value()}":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED)

    sender = webhook.sender_data.chat_id if webhook.sender_data else None
    if sender not in settings.allowed_chat_ids:
        return {"status": "ignored"}           # allowlist: protege a cota e o número

    if webhook.id_message and not await request.app.state.dedup.first_time(webhook.id_message):
        return {"status": "duplicate"}

    # Responde 200 rápido; processa em background para a Green API não reenviar
    background.add_task(request.app.state.handler.handle, webhook)
    return {"status": "accepted"}
```

> **Token do webhook:** no console da Green API, configure a URL do webhook e o token de autorização (campo `webhookUrlToken`). Confirme no console se ele chega como `Authorization: Bearer <token>` e ajuste a comparação se vier diferente.

### 9.4 Mapa feature → Green API

| Feature | Entrada (webhook) | Saída (método Green API) | Observação |
|---|---|---|---|
| Conversa por texto | `textMessage` / `extendedTextMessage` | `sendMessage` | Formatação WhatsApp no gateway |
| Correção | (mesma mensagem) | `sendMessage` (bloco ✏️) | Vem estruturada do agent-api |
| Onboarding | `textMessage` | `sendMessage` | Transparente para o gateway |
| `/revisar`, `/missao`, `/progresso`, `/voz` | `textMessage` começando com `/` | `sendMessage` | Comandos repassados como texto |
| Voz (entrada) | `audioMessage` → baixar `downloadUrl` | `sendMessage` (transcrição + resposta) | Arquivo OGG/MPGA |
| Voz (saída) | — | `sendFileByUpload` com `.ogg` Opus | Validar se vira bolha de voz |
| Missão diária (proativa) | — (cron) | `sendMessage` | Só allowlist, volume mínimo |
| Cota estourada | `quotaExceeded` | — | Logar e avisar; plano grátis = 3 chats |

### 9.5 Alternativa ao webhook: polling

Se o webhook der trabalho no começo (URL pública, token), a Green API também permite buscar notificações por polling (`receiveNotification` / `deleteNotification`). Serve para testar local sem expor URL, mas em produção prefira o webhook.

---

## 10. Persistência

```python
# db/tables.py
from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class LearnerRow(Base):
    __tablename__ = "learners"
    user_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    display_name: Mapped[str] = mapped_column(default="")
    level: Mapped[str] = mapped_column(String(2), default="A1")
    interests: Mapped[str] = mapped_column(default="")        # CSV simples no MVP
    onboarded: Mapped[bool] = mapped_column(default=False)
    voice_replies: Mapped[bool] = mapped_column(default=False)
    streak_days: Mapped[int] = mapped_column(default=0)


class ReviewCardRow(Base):
    __tablename__ = "review_cards"
    card_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learners.user_id"), index=True)
    front: Mapped[str]
    back: Mapped[str]
    category: Mapped[str] = mapped_column(String(20))
    box: Mapped[int] = mapped_column(default=1)
    due_at: Mapped[datetime] = mapped_column(index=True)
```

```python
# db/repository.py
from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from agent_api.domain.models import LearnerProfile, ReviewCard


class LearnerRepository(Protocol):
    async def get_or_create(self, user_id: str) -> LearnerProfile: ...
    async def save_profile(self, profile: LearnerProfile) -> None: ...
    async def add_cards(self, cards: Sequence[ReviewCard]) -> None: ...
    async def next_due_card(self, user_id: str, now: datetime) -> ReviewCard | None: ...
    async def update_card(self, card: ReviewCard) -> None: ...
```

Use migrações com Alembic desde o início. Deixe o `pgvector` para depois, quando entrar RAG de conteúdo (Tatoeba, Wiktionary).

---

## 11. Testes

```python
# tests/test_srs.py
from datetime import UTC, datetime, timedelta

from agent_api.domain.models import ReviewCard
from agent_api.domain.srs import LAST_BOX, schedule_next

NOW = datetime(2026, 11, 20, tzinfo=UTC)


def _card(box: int) -> ReviewCard:
    return ReviewCard(user_id="u1", front="f", back="b", box=box, due_at=NOW)


def test_correct_answer_moves_card_up() -> None:
    assert schedule_next(_card(2), correct=True, now=NOW).box == 3


def test_wrong_answer_resets_to_first_box() -> None:
    card = schedule_next(_card(4), correct=False, now=NOW)
    assert card.box == 1
    assert card.due_at == NOW + timedelta(days=1)


def test_box_never_exceeds_last() -> None:
    assert schedule_next(_card(LAST_BOX), correct=True, now=NOW).box == LAST_BOX
```

```python
# tests/test_schemas.py (gateway)
import json
from pathlib import Path

from whatsapp_gateway.greenapi.schemas import GreenWebhook, classify

FIXTURES = Path(__file__).parent / "fixtures"


def test_audio_webhook_is_classified_as_audio() -> None:
    payload = json.loads((FIXTURES / "incoming_audio.json").read_text())
    assert classify(GreenWebhook.model_validate(payload)) == "audio"
```

- **Grafo:** use `GenericFakeChatModel` do `langchain_core` (com monkeypatch em `build_chat_model`) para testar o roteamento e os nós sem custo.
- **HTTP externo:** use `respx` para simular a Green API e o AI Gateway.
- **Fixtures reais:** na fase 2, salve os JSONs reais que chegarem no webhook (sem dados pessoais) em `tests/fixtures/`.

---

## 12. Deploy no FastAPI Cloud

```toml
# services/agent-api/pyproject.toml (trecho)
[project]
name = "agent-api"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi[standard]>=0.115",
    "pydantic-settings>=2.4",
    "langgraph>=1.0",
    "langgraph-checkpoint-postgres>=2.0",
    "langchain-openai>=0.3",
    "sqlalchemy[asyncio]>=2.0",
    "psycopg[binary,pool]>=3.2",
    "httpx>=0.27",
]

[dependency-groups]
dev = ["pytest", "pytest-asyncio", "respx", "mypy", "ruff"]

[tool.fastapi]
entrypoint = "agent_api.main:app"

[tool.mypy]
strict = true
plugins = ["pydantic.mypy"]
```

**Passos:**
1. Em cada pasta de serviço: `uv run fastapi dev` para testar local.
2. `uv run fastapi run` para simular produção (confirma que o `entrypoint` com layout `src/` é encontrado).
3. `uv run fastapi deploy` (o primeiro uso abre o navegador para login).
4. Configure as variáveis de ambiente de cada app no FastAPI Cloud (`fastapi cloud env` ou painel).
5. Copie a URL pública do `whatsapp-gateway` e configure `https://<gateway>/webhooks/green-api` no console da Green API.
6. Coloque a URL do `agent-api` em `AGENT_API_URL` no gateway.

**Variáveis de ambiente:**

| Serviço | Variável |
|---|---|
| agent-api | `AI_GATEWAY_API_KEY`, `DATABASE_URL`, `INTERNAL_API_KEY`, `MODEL_*` (opcional) |
| whatsapp-gateway | `GREEN_API_URL`, `GREEN_API_MEDIA_URL`, `GREEN_API_INSTANCE_ID`, `GREEN_API_TOKEN`, `GREEN_WEBHOOK_TOKEN`, `ALLOWED_CHAT_IDS`, `AGENT_API_URL`, `INTERNAL_API_KEY` |

> **Atenção:** `BackgroundTasks` roda no mesmo processo depois da resposta. Se o FastAPI Cloud escalar a zero ou reiniciar no meio, uma resposta pode se perder. Para uso pessoal é aceitável. Se incomodar, troque por uma fila simples (tabela `jobs` no Postgres).

---

## 13. Roadmap de execução

### Fase 0: Setup (1 dia)
- [ ] Chip secundário com WhatsApp ativo (número do bot)
- [ ] Conta na Green API, instância no plano Developer, QR code escaneado com o número do bot
- [ ] Chave do Vercel AI Gateway e confirmação do saldo de créditos
- [ ] Postgres grátis (Neon ou Supabase) e `DATABASE_URL`
- [ ] Repositório com a estrutura da seção 2, `AGENTS.md`, `ARCHITECTURE.md`, `CODE_STYLE.md`
- [ ] `uv`, `ruff`, `mypy --strict` e `pytest` rodando vazios

### Fase 1: agent-api, só texto (2–3 dias)
- [ ] `Settings`, `llm/factory.py`, `domain/`
- [ ] Grafo mínimo: `correct → converse`, checkpointer Postgres
- [ ] `POST /v1/conversations/{user_id}/messages` com `X-Internal-Key`
- [ ] **Validar:** structured output do Claude Haiku via gateway
- [ ] Testes com LLM falso + teste manual via `/docs` do FastAPI
- **Pronto quando:** você conversa pelo Swagger e recebe correção + resposta.

### Fase 2: whatsapp-gateway, só texto (1–2 dias)
- [ ] Schemas do webhook, `GreenApiClient.send_text`, allowlist, dedup
- [ ] Deploy dos dois serviços no FastAPI Cloud e webhook configurado
- [ ] Salvar fixtures reais
- **Pronto quando:** você manda "I go to school yesterday" no WhatsApp e recebe a correção formatada.

### Fase 3: onboarding e perfil (1 dia)
- [ ] Nó `onboarding`, tabela `learners`, `route()` determinístico
- [ ] Comando `/voz on|off` (atualiza `voice_replies`)

### Fase 4: revisão espaçada (1–2 dias)
- [ ] `domain/srs.py` com testes, tabela `review_cards`, Alembic
- [ ] Nó `review` + comando `/revisar`

### Fase 5: voz, entrada (1 dia)
- [ ] Download do `downloadUrl` no gateway e rota `/audio` no agent-api
- [ ] **Validar:** STT pelo gateway em Python. Se não funcionar, use Groq Whisper.

### Fase 6: voz, saída (1 dia)
- [ ] `GatewayTts` com `response_format: "opus"` e `send_voice`
- [ ] **Validar:** se chega como bolha de voz no WhatsApp

### Fase 7: missão diária (1 dia)
- [ ] Nó `mission`, rota `/internal/missions/dispatch`, rota `/outbound` no gateway
- [ ] GitHub Actions com cron

### Fase 8: progresso e polimento (1 dia)
- [ ] `GET /v1/learners/{user_id}/progress` e comando `/progresso`
- [ ] Logs estruturados com a versão do prompt e o custo estimado por turno

### Depois do MVP
- RAG com frases do Tatoeba e definições do Wiktionary (pgvector)
- Avaliação de pronúncia (comparar a transcrição com a frase-alvo)
- Novo gateway (Telegram ou Discord) reaproveitando o `agent-api` sem mudanças

---

## 14. Riscos e mitigação

| Risco | Impacto | Mitigação |
|---|---|---|
| Ban do número do bot (Green API não é oficial) | Perde o bot até trocar de chip | Chip secundário, só allowlist, volume baixo, quase nada proativo |
| Plano grátis da Green API limitado a 3 chats | Não escala para outras pessoas | É uso pessoal. Para abrir para outros, migre para a API oficial trocando só o gateway |
| Webhook reenviado | Resposta duplicada | Dedup por `idMessage` |
| AI Gateway sem endpoint de áudio compatível com Python | Voz atrasa | `Protocol` de STT/TTS e fallback para Groq |
| TTS não sai em OGG/Opus | Áudio chega como arquivo, não como voz | Conversão com ffmpeg ou outro modelo de TTS |
| Custo de voz | Créditos acabam mais rápido | `/voz` desligado por padrão e limite de duração de áudio |
| Processo reinicia durante a task em background | Mensagem sem resposta | Aceitável no MVP. Depois, fila no Postgres |

---

## 15. Pendências para validar antes ou durante o build

1. Structured output do `anthropic/claude-haiku-5.5` pelo endpoint compatível com OpenAI do AI Gateway (fase 1).
2. Endpoints `/audio/transcriptions` e `/audio/speech` do AI Gateway em Python (fases 5 e 6).
3. Formato do token de autorização do webhook na Green API (fase 2).
4. Se `sendFileByUpload` com OGG/Opus vira bolha de voz (fase 6).
5. Se o FastAPI Cloud encontra o `entrypoint` com layout `src/` (fase 2, teste com `fastapi run` local antes).