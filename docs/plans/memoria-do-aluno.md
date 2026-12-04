# Memória e controle do aluno

Status: proposta (2026-12-03). Nada disto está implementado. Escopo: `agent-api` hoje; quando o `core-api` assumir o aluno (ADR 0009), as tabelas e rotas migram com ele.

Três itens pedidos: (1) memória do aluno entre sessões e o que ele pode editar, (2) eval do tutor com modelo falso, (3) painel de conteúdo.

## 1. Memória e controle do aluno

### Estado atual

| Dado | Onde persiste | Entra no prompt do tutor? | Aluno altera? |
|---|---|---|---|
| Idioma ativo, voz, horários de lembrete | `users` | Não | `/idioma`, `/voz`, `/lembretes` |
| Nome, interesses, onboarded | `learners` (por idioma) | Nome, nível e interesses sim | Só no onboarding. **Sem comando.** |
| Nível | `learners` | Sim | `/nivel` |
| Prova-alvo | `learners.exam` | Só no simulado | `/prova` |
| Streak, última missão, alfabeto | `learners` | Não | Automático |
| Erros | `review_cards` (cartões Leitner) | **Não.** Só contagem em `/progresso` | Só revisando |
| Histórico de conversa | `chat_messages` | Últimas 20 falas (`HISTORY_WINDOW`, `tutor/state.py`) | **Não há como apagar** |
| Missões | `missions` | Não | Não |

Resposta direta às perguntas:
- **A memória é salva entre sessões?** Sim, mas é estado estruturado (perfil, cartões, histórico bruto). O tutor não tem memória de longo prazo: o que sai da janela de 20 falas deixa de existir para o modelo.
- **O aluno pode mexer entre sessões?** Só em parte: nível, prova, horários e voz. Nome e interesses não mudam depois do onboarding, e não há como apagar nada.

### Lacunas

1. **Nome e interesses são imutáveis** depois do onboarding.
2. **Os erros não chegam à conversa.** O tutor não sabe que o aluno erra sempre a ordem das palavras ou confunde `ser` e `estar`.
3. **Fatos da vida do aluno se perdem** quando saem da janela. Ex.: "sou enfermeira e preciso de inglês para hospital" vira só categoria de interesse, ou nada.
4. **Sem apagar nem exportar dados.** LGPD (art. 18: eliminação e portabilidade) pede um fluxo antes de qualquer uso público.
5. **Histórico sem prazo de retenção.**

### Proposta

- **P1. Fatos curtos, não transcrição.** Nova tabela `learner_facts` (`user_id`, `language`, `text` em português até 200 caracteres, `kind` em `goal | context | struggle`, `created_at`). Limite de 20 fatos por idioma; ao passar, o mais antigo sai. *Ponytail: limite fixo, sem ranking; subir quando houver aluno que precise de mais.*
- **P2. Quem escreve: ao rolar a janela.** Quando uma fala sai das últimas 20, um agente pequeno (YAML em `prompts/`, `memory_extractor.yaml`) lê só essas falas e devolve 0 a 2 fatos novos, ou nenhum. Sem cron e sem resumo de sessão: a extração acontece no próprio turno em que a janela estoura, e só nesse caso.
- **P3. Quem lê.** `PromptContext` ganha `learner_facts` (lista) e `weak_categories` (as 2 categorias com mais erros nos últimos 14 dias, de `mistake_counts`). Só os agentes de conversa e correção recebem esses campos.
- **P4. Comandos de edição** em `api/commands.py` (`LOCAL_COMMANDS`):
  - `/nome <nome>`: troca o nome.
  - `/interesses a,b`: troca os interesses, validados contra `Interest`.
  - `/memoria`: lista os fatos numerados.
  - `/memoria apagar <n>` e `/memoria limpar`.
- **P5. Apagar tudo.** `/apagar-dados` pede confirmação (`/apagar-dados sim`) e apaga `learners`, `review_cards`, `missions`, `chat_messages` e `users` daquele `user_id`. Exportação: `/anki` já cobre os cartões; o resto fica para depois.
- **P6. Retenção do histórico.** Proposta: apagar `chat_messages` com mais de 90 dias, em job diário. Confirmar o prazo antes de implementar.

### Decisões abertas (preciso da sua resposta)

1. **Retenção:** 90 dias serve, ou prefere outro prazo ou nenhum?
2. **Envio ao provedor:** a extração de fatos manda falas do aluno ao modelo. Isso já acontece na conversa; a extração só repete o envio para as falas que saem da janela. Confirma que é aceitável, ou prefere extração só com regra (sem LLM)?
3. **Nome e interesses:** `/nome` e `/interesses` como comandos, ou o tutor muda isso em linguagem natural ("quero mudar meu nome para X")? Comando é mais simples e previsível.

### Critérios de pronto

- `/memoria` lista o que o tutor sabe; `/memoria apagar 2` remove o fato 2 e ele não volta ao prompt.
- Um fato dito em uma sessão aparece no prompt de uma conversa depois da janela ter rolado (teste com `FunctionModel`, ver item 2).
- `/apagar-dados sim` deixa zero linhas do `user_id` nas tabelas listadas em P5.
- `/nome` e `/interesses` atualizam `learners` e o próximo prompt já usa o novo valor.

## 2. Eval do tutor com modelo falso

- Suíte pequena: conversa, correção e revisão rodam com `FunctionModel` + `agent.override` (ver `tests/conftest.py`), sem chamada real.
- Checa só contrato: a saída valida o schema, o `learner_facts` chega ao prompt, e o comando correto é roteado.
- Um teste de regressão com modelo real fica para depois, com custo controlado e fora do `uv run pytest` padrão.

Critério: `uv run pytest` cobre os três fluxos com modelo falso, e nenhum teste depende de rede.

## 3. Painel de conteúdo

- Não criar painel novo. O `core-api` já tem o app `catalog` (`Lesson`, `Language`, `Expression`); o Django admin resolve a edição de lições e expressões.
- O que falta é só registrar no `admin.py` e garantir que o `api.py` do catálogo devolve o que o app precisa.
- Conteúdo que o agente gera (missões, simulados) não entra no painel nesta fase.

Critério: um professor edita uma lição no admin do Django e o app mostra a mudança na próxima consulta.
