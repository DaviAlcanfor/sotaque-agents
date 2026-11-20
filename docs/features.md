# Features

| Feature | Comportamento | Onde mora |
|---|---|---|
| Idioma (`/idioma`) | Primeiro contato mostra o menu; `/idioma fr\|zh\|ar\|en` troca. Perfil, conversa, cartões e streak são por idioma; resolvido sem LLM | `api/language.py`, `domain/languages.py` |
| Alfabeto (`/alfabeto`) | Só idiomas `DIFFERENT` (árabe, chinês): lições de 3 símbolos com imagem e legenda; cada símbolo vira cartão (`category=alphabet`) que `/revisar` pratica com correção determinística. Idiomas latinos recebem um aviso | `graph/nodes/alphabet.py`, `alphabet/` |
| Onboarding | Enquanto `onboarded=False`, coleta nome, nível e interesses em português, uma pergunta por vez | `graph/nodes/onboarding.py` |
| Conversa + correção | Corrige até 3 erros (explicação em pt) e responde no idioma ativo, em nível simples, terminando com pergunta | `correction.py`, `conversation.py` |
| Revisão (`/revisar`) | Cada erro vira cartão Leitner (5 caixas). Resposta igual ao esperado (normalizada) acerta; senão o LLM julga | `review.py`, `domain/srs.py` |
| Missão (`/missao`, cron 08:00) | Gera missão pelos interesses, salva em `missions`. Responder no idioma da missão no mesmo dia soma ao streak (dia em America/Sao_Paulo) | `mission.py`, `api/turn.py` |
| Progresso (`/progresso`) | Nível, streak, erros por categoria e próximo objetivo. Sem LLM | `GET /v1/learners/{id}/progress` |
| Voz entrada | Gateway baixa o áudio, agent-api transcreve e roda o mesmo grafo; resposta traz `transcript` | `audio/stt.py` |
| Voz saída (`/voz on\|off`) | Só respostas de conversa no idioma estudado viram nota de voz OGG/Opus | `audio/tts.py` |

Regras: o idioma ativo vale para conversa, revisão, missão, progresso e STT; o nome do aluno é reaproveitado ao começar um idioma novo; `/voz` e `/progresso` são tratados no gateway; `/revisar` com cartão pendente repete a pergunta.
