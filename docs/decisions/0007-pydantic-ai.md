# 0007 · Orquestração: Pydantic AI, sem grafo

**Decisão:** trocar LangChain/LangGraph por Pydantic AI. Sem `pydantic-graph`: o roteamento é um `dispatch` em Python puro.
**Motivo:** o grafo era um `if/elif` determinístico (`route()`) e o único recurso de framework usado era o checkpointer. Pydantic AI dá saída estruturada tipada (`output_type`), uso de tokens por rodada (`RunUsage`) e testes com `FunctionModel`, sem `assert isinstance` nem monkeypatch em cada módulo.
**Estado:** o modo de prática pendente (`Pending`) vai em `learners.pending` (JSON) e o histórico em `chat_messages`, ambos por (usuário, idioma), via migração Alembic 0002. O checkpoint antigo foi descartado (uso pessoal); as tabelas `checkpoints*` ficam órfãs e podem ser apagadas.
**Ponto único de LLM:** `llm/factory.py` (`build_model` + `run_agent`). Continua usando o endpoint compatível com OpenAI do AI Gateway da Vercel.
**Saída:** se um dia houver fluxos longos com pausa e retomada (humano no meio), `pydantic-graph` ou durable execution entram sobre os mesmos handlers.
