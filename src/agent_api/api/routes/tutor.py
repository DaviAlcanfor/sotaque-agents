from fastapi import APIRouter, Depends

from agent_api.api.deps import require_internal_key
from agent_api.domain.models import LearnerProfile
from agent_api.domain.pending import ChatLine
from agent_api.llm.agents import correction_agent, tutor_agent
from agent_api.llm.factory import to_model_messages
from agent_api.prompts.context import prompt_context
from agent_api.schemas.tutor import TurnContext, TurnProposal

router = APIRouter(tags=["tutor"], dependencies=[Depends(require_internal_key)])


@router.post("/tutor/turns")
async def post_turn(body: TurnContext) -> TurnProposal:
    """Corrige a fala e continua a conversa, como `Correct` → `Converse`, sem banco: quem
    guarda o histórico e os cartões é o core-api."""
    learner = LearnerProfile(
        user_id="app", language=body.language, level=body.level, display_name=body.learner_name
    )
    context = prompt_context(learner)

    correction = (await correction_agent.run(body.text, deps=context)).output
    history = to_model_messages([ChatLine(role=line.role, text=line.text) for line in body.history])
    reply = await tutor_agent.run(
        body.text,
        deps=context.model_copy(update={"had_mistakes": correction.has_mistakes}),
        message_history=history,
    )

    return TurnProposal(
        reply=reply.output,
        corrections=correction.mistakes,
        natural_version=correction.natural_version,
    )
