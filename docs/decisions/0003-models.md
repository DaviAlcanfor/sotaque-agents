# 0003 · Modelos custo-benefício via Vercel AI Gateway

**Decisão:** conversa em `openai/gpt-6-luna`, saídas estruturadas em `anthropic/claude-haiku-5.5`, STT `openai/whisper-1`, TTS `openai/tts-1`.
**Motivo:** US$ 0,10/1M tokens de entrada e US$ 0,50/1M de saída; os créditos da Vercel já existem.
**Configuração:** nomes de modelo e preços (para o log de custo) vêm de `Settings`/variáveis de ambiente. Trocar modelo não exige mudar código.
**Em aberto:** validar `with_structured_output` com o Haiku via endpoint OpenAI-compatível (PLAN.md §15).
