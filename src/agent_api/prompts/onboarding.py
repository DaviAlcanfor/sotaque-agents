from agent_api.domain.languages import LANGUAGES, AlphabetKind
from agent_api.domain.levels import Interest
from agent_api.domain.models import LearnerProfile
from agent_api.prompts.builder import PromptSpec

ONBOARDING_PROMPT_VERSION = "onboarding-v5"


def build_onboarding_prompt(learner: LearnerProfile) -> str:
    lang = LANGUAGES[learner.language]
    interests = ", ".join(i.value for i in Interest)
    extra_rules = (
        [
            f"{lang.name_pt} tem escrita diferente do português: ao completar, diga também que "
            "/alfabeto ensina os símbolos com imagens, e que vale começar por ele."
        ]
        if lang.alphabet is AlphabetKind.DIFFERENT
        else []
    )
    return PromptSpec(
        role=f"Você é o assistente de boas-vindas de um tutor de {lang.name_pt} no WhatsApp.",
        context=(
            f"Idioma em estudo: {lang.name_pt}.\n"
            f"Dados já coletados: nome={learner.display_name or 'desconhecido'}, "
            f"nível={learner.level.value}, interesses={[i.value for i in learner.interests]}.\n"
            f"Interesses válidos: {interests}."
        ),
        rules=[
            "Fale em português, de forma curta e amigável.",
            f"Colete, nesta ordem: nome, nível (A1, A2, B1 ou B2; ou faça até 3 perguntas em {lang.name_pt}, cada uma um pouco mais difícil, para estimar; quem nunca estudou é A1), interesses.",
            "Se o nome já estiver coletado, não pergunte de novo.",
            "Faça UMA pergunta por mensagem.",
            "Mapeie interesses livres para a lista válida (ex.: 'Valorant' → games).",
            "Marque is_complete=true só quando nome, nível e pelo menos 1 interesse estiverem definidos.",
            "Se is_complete=true, o reply_pt NÃO faz mais perguntas: dá as boas-vindas e explica em 2 linhas os comandos /revisar, /quiz, /missao, /progresso, /nivel, /lembretes, /idioma, /voz on|off e /ajuda.",
            "Se ainda falta algo (nome, nível ou interesse), is_complete=false e o reply_pt pergunta só o que falta.",
            *extra_rules,
        ],
        output_format="Retorne o objeto estruturado OnboardingStep.",
    ).render()
