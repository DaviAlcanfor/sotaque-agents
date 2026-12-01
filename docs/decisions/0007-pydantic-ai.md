# 0007 · Orquestração: Pydantic AI + pydantic-graph, agentes em YAML

**Decisão:** trocar LangChain/LangGraph por Pydantic AI, usando o que a lib já traz pronto:
- **Agentes em YAML** (`prompts/*.yaml`), carregados com `AgentSpec.from_file` + `Agent.from_spec`. Instruções são
  templates Handlebars validados contra o `PromptContext` ao carregar. `model_settings` (temperatura, timeout) e
  `capabilities` ficam no YAML; o nome do modelo continua vindo de `Settings` (pelo `metadata.role`).
- **Grafo do pydantic-graph** (`tutor/graph.py`): nós `BaseNode`, arestas pelas anotações de retorno, `Route`
  determinístico. Uma execução por mensagem.
- **Provedor `VercelProvider`** para o AI Gateway, no lugar de montar o cliente OpenAI à mão.
- **Busca:** capability `WebSearch(local="duckduckgo")` no agente de criadores, no lugar do código manual que chamava
  o `perplexity/sonar`. O Chat Completions do AI Gateway não tem busca nativa, então cai no DuckDuckGo.
- **Testes:** `FunctionModel` + `agent.override` em todos os agentes (`ALL_AGENTS`), `ALLOW_MODEL_REQUESTS=False`.

**Estado entre mensagens:** o modo de prática pendente (`Pending`) vai em `learners.pending` e o histórico em
`chat_messages`, por (usuário, idioma), via migração 0002. O checkpoint antigo foi descartado (uso pessoal); as
tabelas `checkpoints*` ficam órfãs e podem ser apagadas. O pydantic-graph atual não tem persistência de estado do grafo,
e o fluxo não precisa: cada rodada começa em `Route`.

**O que não migrou para a lib:** fala (TTS) e transcrição (STT). O Pydantic AI não gera áudio, e o AI Gateway não aceita
áudio no Chat Completions; as rotas `/v4/ai/speech-model` e `/v4/ai/transcription-model` já validadas continuam em `audio/`.

**Riscos:** DuckDuckGo pode limitar requisições vindas de IPs de nuvem; se acontecer, trocar o `local` por
`tavily_search_tool` (precisa de chave) sem mudar o resto. Nada desta migração foi testado contra o modelo real.
