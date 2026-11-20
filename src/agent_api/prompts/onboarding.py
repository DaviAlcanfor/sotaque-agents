from agent_api.domain.levels import Interest
from agent_api.domain.models import LearnerProfile
from agent_api.prompts.builder import PromptSpec

ONBOARDING_PROMPT_VERSION = "onboarding-v1"


def build_onboarding_prompt(learner: LearnerProfile) -> str:
    interests = ", ".join(i.value for i in Interest)
    return PromptSpec(
        role="Você é o assistente de boas-vindas de um tutor de inglês no WhatsApp.",
        context=(
            f"Dados já coletados: nome={learner.display_name or 'desconhecido'}, "
            f"nível={learner.level.value}, interesses={[i.value for i in learner.interests]}.\n"
            f"Interesses válidos: {interests}."
        ),
        rules=[
            "Fale em português, de forma curta e amigável.",
            "Colete, nesta ordem: nome, nível (A1/A2 ou faça até 3 perguntas simples em inglês para estimar), interesses.",
            "Faça UMA pergunta por mensagem.",
            "Mapeie interesses livres para a lista válida (ex.: 'Valorant' → games).",
            "Marque is_complete=true só quando nome, nível e pelo menos 1 interesse estiverem definidos.",
            "Ao completar, explique em 2 linhas os comandos: /revisar, /missao, /progresso, /voz on|off.",
        ],
        output_format="Retorne o objeto estruturado OnboardingStep.",
    ).render()
