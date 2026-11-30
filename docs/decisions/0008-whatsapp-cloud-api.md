# 0008 · Canal: WhatsApp Cloud API oficial da Meta

**Decisão:** substituir a Green API pela Cloud API da Meta no `whatsapp-gateway` (supera a [0001](0001-green-api.md)).
**Motivo:** canal oficial, sem risco de banimento do número por automação não autorizada, e caminho aberto para outros usuários.
**Custo:** a janela de 24h. Texto livre só até 24h depois da última mensagem do aluno; depois, só template aprovado. Missão diária e lembretes são proativos, então:
- o gateway tenta enviar o conteúdo; se a Meta responder erro 131047, manda o template `META_NUDGE_TEMPLATE` e descarta o conteúdo (o aluno responde `/missao` ou `/revisar`);
- sem fila de entrega pendente (atalho marcado com `ponytail:` em `handler.py`).
**Segurança:** o POST do webhook exige `X-Hub-Signature-256` (HMAC-SHA256 do corpo cru com o app secret); o GET responde o handshake só com o `hub.verify_token` correto.
**Identidade:** `user_id` = `wa_id` (só dígitos). Contas brasileiras antigas chegam sem o nono dígito; `canonical_number` padroniza.
**Teste:** o número de teste da Meta aceita até 5 destinatários verificados, suficiente para uso pessoal.
