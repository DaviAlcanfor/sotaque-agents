# Features

| Feature | Comportamento | Onde mora |
|---|---|---|
| Idioma (`/idioma`) | Primeiro contato mostra o menu; `/idioma fr\|zh\|ar\|en` troca. Perfil, conversa, cartões e streak são por idioma; resolvido sem LLM | `api/language.py`, `domain/languages.py` |
| Lembretes (`/lembretes`) | Cron de hora em hora; no horário do aluno (padrão 09h e 19h, Brasília) o bot já abre uma sessão: `/revisar` se há cartões vencidos, senão a próxima lição do alfabeto, senão não manda nada | `api/routes/internal.py`, `domain/reminders.py` |
| Quiz (`/quiz`) | 5 perguntas A/B/C/D com placar; atualiza o cartão como uma revisão; `/sair` para parar | `tutor/nodes/quiz.py`, `domain/quiz.py` |
| Macetes | Cartão com 3 erros ganha um macete de palavra-chave (LLM), em `/revisar` e `/quiz` | `tutor/mnemonic.py`, `prompts/mnemonic.yaml`, [memorization.md](memorization.md) |
| Níveis (`/nivel`) | A1 a B2; cada nível tem orientação própria de vocabulário e tamanho de resposta | `domain/levels.py` |
| Provas (`/prova`, `/simulado`) | Meta de prova por idioma (TOEFL, IELTS, DELF, DELE, CILS, HSK); simulado de escrita, fala, leitura ou vocabulário com feedback por critérios (nota estimada, não oficial) | `domain/exams.py`, `tutor/nodes/exam.py` |
| Criadores (`/criadores`) | Busca na web (capability `WebSearch` do Pydantic AI; DuckDuckGo no AI Gateway) por YouTubers, streamers e podcasts no idioma; só mostra o que veio com fonte | `prompts/creators.yaml`, `search/web.py`, `api/commands.py` |
| Anki (`/anki`) | Exporta os cartões do idioma ativo como `.apkg` | `export/anki.py` |
| Alfabeto (`/alfabeto`) | Só idiomas `DIFFERENT` (árabe, chinês): lições de 3 símbolos com imagem e legenda; cada símbolo vira cartão (`category=alphabet`) que `/revisar` pratica com correção determinística. Idiomas latinos recebem um aviso | `tutor/nodes/alphabet.py`, `alphabet/` |
| Onboarding | Enquanto `onboarded=False`, coleta nome, nível e interesses em português, uma pergunta por vez | `tutor/nodes/onboarding.py` |
| Conversa + correção | Corrige até 3 erros (explicação em pt) e responde no idioma ativo, em nível simples, terminando com pergunta | `correction.py`, `conversation.py` |
| Eventos do BI | Cada rodada junta eventos (mensagem com o tamanho, correção com a categoria, cartão revisado, missão, onboarding, subida de nível) e manda ao core-api depois de responder. Canal pelo id (`tg:` = Telegram). Sem texto, áudio ou telefone; core-api fora do ar não afeta o aluno | `analytics.py`, `api/routes/conversations.py` |
| Turno do app (`POST /v1/tutor/turns`) | Mesma correção + conversa, sem banco: o core-api manda idioma, nível, nome e até 20 falas; volta resposta e correções. Áudio: `POST /v1/tutor/transcriptions` (base64) só transcreve. Quem grava histórico e cartões é o core-api | `api/routes/tutor.py`, `schemas/tutor.py` |
| Modo ao vivo (`POST /v1/tutor/live-sessions`) | Chamada de voz bate e volta com o tutor. Cria uma sessão do OpenAI Realtime com as instruções de `prompts/live.yaml` (tutor, nível, interesses) e devolve só a chave efêmera (2 min para conectar); o app abre o WebSocket direto com a OpenAI. Sem `OPENAI_API_KEY`, 503. A legenda do tutor é traduzida quando o aluno toca nela (`POST /v1/tutor/translations`, modelo estruturado) | `audio/realtime.py`, `prompts/live.yaml`, `prompts/translation.yaml` |
| Ligar ao app (`/conectar 123456`) | O app mostra o código (Perfil → Conectar WhatsApp, 10 min); o bot manda ao core-api (`POST /api/v1/internal/chat-links`) o código, os idiomas, níveis e cartões do aluno, que entram na conta do app (cópia). Funciona antes de escolher idioma. Missão e macete do app usam `POST /v1/tutor/missions` e `/v1/tutor/mnemonics`, sem banco | `api/chat_link.py`, `api/routes/tutor.py` |
| Revisão (`/revisar`) | Cada erro vira cartão Leitner (5 caixas). Resposta igual ao esperado (normalizada) acerta; senão o LLM julga | `review.py`, `domain/srs.py` |
| Missão (`/missao`, cron 08:00) | Gera missão pelos interesses, salva em `missions`. Responder no idioma da missão no mesmo dia soma ao streak (dia em America/Sao_Paulo) | `mission.py`, `api/turn.py` |
| Progresso (`/progresso`) | Nível, streak, erros por categoria e próximo objetivo. Sem LLM | `GET /v1/learners/{id}/progress` |
| Voz entrada | Gateway baixa o áudio, agent-api transcreve e roda o mesmo tutor; resposta traz `transcript` | `audio/stt.py` |
| Voz saída (`/voz on\|off`) | Só respostas de conversa no idioma estudado viram nota de voz OGG/Opus | `audio/tts.py` |

## Futuras

Cruzamento da lista de features desejadas com o que já existe. Status: ✅ já tem, 🟡 parcial (falta o que está na coluna "Falta"), ⬜ não existe.

| Feature desejada | Status | Já temos | Falta |
|---|---|---|---|
| Conversação com tutor de IA | ✅ | Conversa + correção, voz entrada/saída | — |
| Correção instantânea com explicação gramatical | 🟡 | Até 3 erros por mensagem com explicação em pt; erro vira cartão com categoria | Explicação da regra gramatical (nome da regra + exemplo extra), não só "o que errou" |
| Teste de nivelamento | 🟡 | Onboarding pergunta o nível (autodeclarado); `/quiz` e `/simulado` | Teste adaptativo que define o nível A1–B2 sozinho (reaproveita `domain/quiz.py` e `domain/exams.py`) |
| Trilhas adaptativas de aprendizagem | 🟡 | Níveis A1–B2, trilha de alfabeto, erros por categoria, "próximo objetivo" no `/progresso` | Trilha que escolhe a próxima lição pelo desempenho (categorias fracas, cartões vencidos) e sobe o nível |
| Missões práticas | ✅ | `/missao` diária pelos interesses, ligada ao streak | Missões encadeadas ou por situação (restaurante, aeroporto) se quiser variar |
| Correção de redações linha por linha | 🟡 | Simulado de escrita com feedback por critérios e nota estimada | Devolver o texto do aluno frase a frase com correção e motivo em cada linha |
| Vocabulário personalizado | 🟡 | Interesses coletados no onboarding; cartões nascem dos erros; macetes | Gerar listas de vocabulário por interesse e nível e já virar cartão (hoje só erro vira cartão) |
| Flashcards com repetição espaçada | ✅ | Leitner de 5 caixas, `/revisar`, `/quiz`, macetes, exportação Anki | Importar `.apkg` (roadmap); trocar Leitner por SM-2/FSRS só se a retenção pedir |
| Áudio e treinamento de pronúncia | 🟡 | STT na entrada, TTS na saída | Avaliar a pronúncia do aluno (comparar fala com texto-alvo); tons do chinês |
| Histórico de evolução | 🟡 | `/progresso` mostra nível, streak e erros por categoria hoje | Série temporal (snapshots por semana) para mostrar evolução, não só o estado atual |

Ordem sugerida (menor esforço, maior reaproveitamento): explicação gramatical (só prompt) → redação linha a linha (só prompt + handler de exame) → nivelamento (quiz existente) → vocabulário personalizado (gera cartões) → histórico (tabela de snapshots) → trilha adaptativa (depende de nivelamento e histórico) → pronúncia (depende de provedor externo).

Regras: o idioma ativo vale para conversa, revisão, missão, progresso e STT; o nome do aluno é reaproveitado ao começar um idioma novo; `/voz` e `/progresso` são tratados no gateway; `/revisar` com cartão pendente repete a pergunta.
