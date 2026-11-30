# 0001 · Canal: WhatsApp via Green API

> **Substituída pela [0008](0008-whatsapp-cloud-api.md).**

**Decisão:** usar a Green API (plano Developer, grátis) com um chip secundário.
**Motivo:** uso pessoal; o plano grátis cobre 1 instância e 3 chats; sem templates nem janela de 24h.
**Risco:** canal não oficial, o número do bot pode ser banido. Mitigação: allowlist, volume baixo, só uma mensagem proativa por dia.
**Saída:** para abrir a outros usuários, trocar só o `whatsapp-gateway` pela API oficial.
