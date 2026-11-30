# Features

| Feature | Comportamento | Onde mora |
|---|---|---|
| Idioma (`/idioma`) | Primeiro contato mostra o menu; `/idioma fr\|zh\|ar\|en` troca. Perfil, conversa, cartões e streak são por idioma; resolvido sem LLM | `api/language.py`, `domain/languages.py` |
| Lembretes (`/lembretes`) | Cron de hora em hora; no horário do aluno (padrão 09h e 19h, Brasília) o bot já abre uma sessão: `/revisar` se há cartões vencidos, senão a próxima lição do alfabeto, senão não manda nada | `api/routes/internal.py`, `domain/reminders.py` |
| Quiz (`/quiz`) | 5 perguntas A/B/C/D com placar; atualiza o cartão como uma revisão; `/sair` para parar | `tutor/handlers/quiz.py`, `domain/quiz.py` |
| Macetes | Cartão com 3 erros ganha um macete de palavra-chave (LLM), em `/revisar` e `/quiz` | `tutor/handlers/memory.py`, [memorization.md](memorization.md) |
| Níveis (`/nivel`) | A1 a B2; cada nível tem orientação própria de vocabulário e tamanho de resposta | `domain/levels.py` |
| Provas (`/prova`, `/simulado`) | Meta de prova por idioma (TOEFL, IELTS, DELF, DELE, CILS, HSK); simulado de escrita, fala, leitura ou vocabulário com feedback por critérios (nota estimada, não oficial) | `domain/exams.py`, `tutor/handlers/exam.py` |
| Criadores (`/criadores`) | Busca na web (`perplexity/sonar`) por YouTubers, streamers e podcasts no idioma; só mostra o que veio com fonte | `search/web.py`, `api/commands.py` |
| Anki (`/anki`) | Exporta os cartões do idioma ativo como `.apkg` | `export/anki.py` |
| Alfabeto (`/alfabeto`) | Só idiomas `DIFFERENT` (árabe, chinês): lições de 3 símbolos com imagem e legenda; cada símbolo vira cartão (`category=alphabet`) que `/revisar` pratica com correção determinística. Idiomas latinos recebem um aviso | `tutor/handlers/alphabet.py`, `alphabet/` |
| Onboarding | Enquanto `onboarded=False`, coleta nome, nível e interesses em português, uma pergunta por vez | `tutor/handlers/onboarding.py` |
| Conversa + correção | Corrige até 3 erros (explicação em pt) e responde no idioma ativo, em nível simples, terminando com pergunta | `correction.py`, `conversation.py` |
| Revisão (`/revisar`) | Cada erro vira cartão Leitner (5 caixas). Resposta igual ao esperado (normalizada) acerta; senão o LLM julga | `review.py`, `domain/srs.py` |
| Missão (`/missao`, cron 08:00) | Gera missão pelos interesses, salva em `missions`. Responder no idioma da missão no mesmo dia soma ao streak (dia em America/Sao_Paulo) | `mission.py`, `api/turn.py` |
| Progresso (`/progresso`) | Nível, streak, erros por categoria e próximo objetivo. Sem LLM | `GET /v1/learners/{id}/progress` |
| Voz entrada | Gateway baixa o áudio, agent-api transcreve e roda o mesmo tutor; resposta traz `transcript` | `audio/stt.py` |
| Voz saída (`/voz on\|off`) | Só respostas de conversa no idioma estudado viram nota de voz OGG/Opus | `audio/tts.py` |

Regras: o idioma ativo vale para conversa, revisão, missão, progresso e STT; o nome do aluno é reaproveitado ao começar um idioma novo; `/voz` e `/progresso` são tratados no gateway; `/revisar` com cartão pendente repete a pergunta.
