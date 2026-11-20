# CODE_STYLE.md

- Funções com no máximo 3 parâmetros. Acima disso, use um `dataclass` ou modelo Pydantic.
- Sem números mágicos: crie constantes `Final` nomeadas (`MAX_AUDIO_BYTES: Final = ...`).
- `dataclass(frozen=True, slots=True)` para valores de domínio e Pydantic para fronteiras (HTTP, LLM, webhook).
- `Protocol` para dependências trocáveis (repositório, STT, TTS), para testar sem rede.
- Docstrings curtas explicando o **porquê**, sem repetir o que o código já diz.
- Erros de domínio com exceções próprias (`AudioTooLargeError`) mapeadas para HTTP em um lugar só.
- Atalhos deliberados levam um comentário `ponytail:` com o teto e o caminho de upgrade.
