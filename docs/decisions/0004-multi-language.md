# 0004 · Multi-idioma (francês, chinês, árabe, inglês)

**Contexto:** o plano original (PLAN.md) era um tutor só de inglês. O objetivo real é aprender vários idiomas, começando por francês, chinês e árabe; inglês entra como mais um.

**Decisão:**
- O idioma é dado do aluno, não do código. `domain/languages.py` guarda tudo que muda por idioma (nome, parceiro, código do STT, regra de escrita, exemplos de few-shot). Adicionar idioma = uma entrada nesse catálogo.
- Perfil por **(usuário, idioma)**: nível, interesses, onboarding e streak são por idioma. Preferências globais (idioma ativo, `/voz`) ficam na tabela `users`.
- **Uma conversa por idioma**: `thread_id = "{user_id}:{idioma}"`, para o histórico de um idioma não contaminar o outro. Cartões de revisão e missões também são por idioma.
- Escolha e troca de idioma (`/idioma`) são resolvidas sem LLM, antes do grafo. O onboarding reaproveita o nome já informado em outro idioma.
- A missão diária e o `/progresso` usam o idioma ativo.

**Escolhas de conteúdo (revisáveis):**
- Chinês: mandarim, caracteres simplificados, vocabulário HSK 1–2, pinyin com tons em toda frase.
- Árabe: padrão moderno (Fusha), com transliteração em toda frase. Os dialetos (egípcio, levantino, etc.) ficaram de fora.
- A escala de nível continua CEFR (A1–B1) para todos os idiomas.

**Riscos:** a qualidade de correção e de TTS/STT em chinês e árabe é menos previsível que em francês e inglês. Validar com uso real e ajustar os prompts (`*-v2`).
