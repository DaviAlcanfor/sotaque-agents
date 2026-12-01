# 0006 · Hábito diário, quiz, macetes, descoberta de conteúdo, níveis até B2 e provas

## O que estava faltando
- Só existia **uma** mensagem proativa por dia (a missão), e nada de "puxar" o aluno para estudar.
- Nível só A1–A2.
- Sem quiz interativo, sem macetes, sem ajuda para achar conteúdo de imersão, sem preparação para provas.

## Decisões

### 1. Estudo constante (estilo Anki, mas o bot vem até você)
- **Lembretes** em horários do aluno (padrão 09h e 19h, fuso America/Sao_Paulo). `/lembretes on|off|9 13 20`.
- Um cron **de hora em hora** chama `POST /internal/reminders/dispatch`. O servidor decide quem está no horário, para não depender do cron para a regra.
- O lembrete **já inicia a sessão**: se há cartões vencidos, dispara `/revisar` (a primeira pergunta já chega, e a resposta do aluno é a resposta do cartão). Se não há, e a trilha de alfabeto não terminou, manda a próxima lição. Se não há nada a fazer, **não manda nada**.
- Limite de segurança: no máximo uma mensagem por horário, no máximo 4 horários por dia. Mensagem proativa em canal não oficial aumenta o risco de ban, então o padrão é conservador e o aluno controla.

### 2. AnkiDroid
- **Sincronizar direto não é possível.** A API do AnkiDroid só existe dentro do Android (content provider no aparelho) e o AnkiConnect só roda no desktop; um servidor não alcança nenhum dos dois.
- **Feito:** `/anki` exporta os cartões do idioma ativo como `.apkg` (genanki) e envia pelo WhatsApp; o aluno abre no AnkiDroid.
- **Não feito:** importar baralhos do Anki. Exige ler `.apkg` (formato mudou entre versões do Anki) e receber documentos no webhook. Fica como próximo passo.

### 3. Quiz interativo
- `/quiz`: 5 perguntas de múltipla escolha, respondidas com A, B, C ou D, com placar no final. Resultado atualiza o cartão (conta como revisão).
- Texto A/B/C/D em vez de enquete do WhatsApp: a Green API tem `sendPoll` e o webhook `pollUpdateMessage`, mas exige ligar `pollMessageWebhook` e há relato de enquetes que não aparecem em alguns Androids. Enquete fica como melhoria depois de validar com uma instância real.
- Alfabeto: distratores vêm do currículo (alternativas plausíveis). Cartões de erro: distratores vêm de outros cartões (mais fáceis; é reconhecimento, não recuperação).

### 4. Macetes de memorização (só os que têm base)
Base: Dunlosky et al. (2013), *Psychological Science in the Public Interest*: **prática de recuperação** e **prática espaçada** têm utilidade alta; o **macete de palavra-chave** tem utilidade baixa como método geral e a durabilidade é discutida; relatos indicam ganho quando combinado com recuperação.
- Núcleo (já existe): recuperação ativa (cartões e quiz) + espaçamento (Leitner).
- Macete de palavra-chave **só em itens teimosos**: cartão que errou 3 vezes ganha um macete gerado (palavra em português que soa parecido + cena vívida; para letras, a forma vira um objeto). Depois, o cartão continua na revisão: o macete ajuda a codificar, não substitui a recuperação.
- Não implementado de propósito: "estilos de aprendizagem", releitura e marca-texto (baixa utilidade).

### 5. Descoberta de conteúdo (criadores, canais, streamers)
- `/criadores <pedido livre>`, ex.: `/criadores valorant, o equivalente do tck10 no Brasil`.
- Usava `perplexity/sonar` pelo AI Gateway; hoje usa a capability `WebSearch` do Pydantic AI (ver 0007). Só mostra o que veio com **fonte** (URL); sem fonte, o bot diz que não conseguiu confirmar. Sempre avisa para conferir os links.
- Considera idioma ativo, nível e interesses. Só por comando; detectar a intenção em conversa livre geraria falso positivo durante a prática.

### 6. Níveis A1 a B2
- `CefrLevel` ganha B2. Cada nível tem orientação própria (tamanho de frase, tempos, vocabulário) usada no tutor, correção e missão. `/nivel b1` ajusta manualmente. O onboarding estima de A1 a B2.

### 7. Preparação para provas
- `/prova` lista as provas do idioma; `/prova delf` define a meta. `/simulado [escrita|fala|leitura|vocabulario]` gera uma tarefa no estilo da prova e o aluno responde (texto ou áudio); o bot devolve feedback por critérios.
- Catálogo: TOEFL e IELTS (inglês), DELF (francês), DELE (espanhol), CILS (italiano), HSK (chinês). Árabe fica sem prova (não há um exame dominante).
- **Limites honestos:** é prática *no estilo* da prova, gerada por LLM, com nota **estimada**; não é nota oficial e não substitui um simulado oficial. Compreensão auditiva fica de fora. TOEFL e IELTS pedem nível mais alto que A1–A2; o bot avisa quando o nível do aluno está abaixo do recomendado.

## Fora do escopo
Importar baralho do Anki, enquetes nativas do WhatsApp, detecção de intenção em conversa livre, compreensão auditiva de provas.
