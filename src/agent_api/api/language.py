from agent_api.db.repository import LearnerRepository
from agent_api.domain.languages import LANGUAGES, Language, language_menu, resolve_language
from agent_api.schemas.conversation import AgentReply

LANGUAGE_COMMAND = "/idioma"


def _switched(language: Language, *, first_time: bool) -> AgentReply:
    spec = LANGUAGES[language]
    if first_time:
        text = f"{spec.label}, ótima escolha! 🎉 Vamos começar: como posso te chamar?"
    else:
        text = f"Idioma ativo: {spec.label}. Pode mandar sua mensagem! (/idioma para trocar)"

    return AgentReply(text=text)


async def _activate(repository: LearnerRepository, user_id: str, language: Language) -> AgentReply:
    profile = await repository.get_or_create(user_id, language)
    await repository.set_active_language(user_id, language)
    # Já tem nome (veio de outro idioma) e perfil pronto: segue direto; senão, onboarding.
    return _switched(language, first_time=not profile.onboarded and not profile.display_name)


async def handle_language(
    user_id: str, text: str, repository: LearnerRepository
) -> AgentReply | None:
    """Escolha e troca de idioma, resolvidas sem LLM. None = siga para o tutor normalmente."""
    stripped = text.strip()
    is_command = stripped.lower().split(maxsplit=1)[:1] == [LANGUAGE_COMMAND]
    active = await repository.get_active_language(user_id)

    if is_command:
        argument = stripped[len(LANGUAGE_COMMAND) :].strip()
        chosen = resolve_language(argument) if argument else None
        if chosen is None:
            current = f"\n\nAtual: {LANGUAGES[active].label}" if active else ""

            return AgentReply(text=language_menu() + current)

        return await _activate(repository, user_id, chosen)

    if active is not None:
        return None

    # Primeiro contato: aceita o nome do idioma como resposta; senão mostra o menu.
    chosen = resolve_language(stripped)
    if chosen is None:
        return AgentReply(text="Oi! Eu sou o Sotaque 👋 " + language_menu())

    return await _activate(repository, user_id, chosen)
