# 0005 · Ensino de alfabeto (idiomas "Different alphabet") + espanhol e italiano

## Problema
Em árabe e chinês, texto e áudio não bastam: o aluno precisa **reconhecer e escrever os símbolos**.
Falta uma trilha de alfabeto, com imagens, antes (e junto) da conversa.

## Classificação
`AlphabetKind` em `domain/languages.py`: `LATIN` ou `DIFFERENT`.
- `DIFFERENT`: árabe e chinês.
- `LATIN`: francês, inglês e os novos **espanhol** e **italiano** (só entram no catálogo, sem trilha de alfabeto).

## O que o aluno vê
Comando `/alfabeto` (só faz sentido em idiomas `DIFFERENT`; nos outros o bot explica que o alfabeto é o latino).

1. **Introdução** na primeira vez: como funciona a escrita (árabe: direita→esquerda, 4 formas por letra; chinês: caractere, pinyin, tons, regras de traço).
2. **Lições de 3 em 3 símbolos.** Cada símbolo chega como **imagem PNG com legenda**:
   - Árabe: a letra nas 4 formas (isolada, inicial, medial, final). Legenda: nome, som, dica em português, palavra de exemplo.
   - Chinês: **ordem dos traços** em uma grade, um passo por quadro, traço novo em vermelho e numerado, último quadro com o caractere completo. Legenda: pinyin com tom, significado.
3. **Prática**: cada símbolo visto vira um cartão de revisão. `/revisar` mostra a imagem (sem a resposta) e o aluno responde o nome/som (árabe) ou pinyin/significado (chinês).
4. **Progresso**: `/progresso` mostra "Alfabeto: 6/28".

## Como fazer (decisões)
| Tema | Decisão | Por quê |
|---|---|---|
| Conteúdo | Currículo **fixo, escrito à mão** (28 letras árabes; 24 caracteres HSK 1 do chinês), sem LLM | Letra e traço não podem alucinar; custo zero; testável |
| Imagens | Geradas na hora com **Pillow** e cacheadas em memória | Sem armazenamento de assets, sem serviço novo |
| Árabe | Formas derivadas da decomposição Unicode das *Presentation Forms-B* + fonte **Noto Naskh Arabic** embutida (OFL) | O Pillow do projeto não tem `raqm` (ligação de letras); as formas de apresentação dispensam o motor |
| Chinês | Contornos dos traços do **hanzi-writer-data** (24 JSONs pequenos, baixados por script) desenhados com Pillow | Não precisa de fonte CJK, e dá a ordem real dos traços |
| Prática | Reaproveita os **cartões Leitner** (`category="alphabet"`, campo `symbol`); correção **determinística** | Uma só mecânica de revisão; sem custo de LLM |
| Progresso do aluno | `alphabet_learned` no perfil (por idioma) | O mesmo aluno pode estar no meio do árabe e do chinês |
| Entrega | `AgentReply.images` (PNG base64 + legenda); o gateway envia com `sendFileByUpload` antes do texto | Contrato continua agnóstico de canal |
| Checkpoint | O grafo guarda só **os símbolos** a mostrar; as imagens são montadas depois, em `run_turn` | Evita gravar PNGs a cada turno no Postgres |

## Fora do escopo (próximos passos)
- Reconhecer escrita à mão (aluno manda foto do que desenhou).
- Treino de tons e áudio nativo de cada letra (TTS de uma letra isolada é ruim; ficou só o áudio de frases).
- Mais caracteres além dos 24 iniciais, GIF animado dos traços, árabe com vogais curtas (harakat).

## Correção de passagem
Comandos (`/missao`, `/alfabeto`) agora têm prioridade sobre um cartão de revisão pendente e o descartam. Antes, `/missao` no meio de uma revisão era corrigido como se fosse a resposta do cartão.

## Licenças dos dados
Noto Naskh Arabic: SIL OFL 1.1. hanzi-writer-data: Arphic Public License (derivado do makemeahanzi). Os avisos ficam em `NOTICE.md`.
