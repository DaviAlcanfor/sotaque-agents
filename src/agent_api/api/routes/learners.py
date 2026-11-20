from fastapi import APIRouter, Depends

from agent_api.api.deps import RepositoryDep, require_internal_key
from agent_api.schemas.learner import LearnerProfileOut, PreferencesIn, ProgressOut

router = APIRouter(tags=["learners"], dependencies=[Depends(require_internal_key)])

# Meta simples por categoria de erro mais frequente; sem LLM.
_GOAL_BY_CATEGORY = {
    "grammar": "dominar a gramática básica (passado simples e presente simples)",
    "vocabulary": "ampliar o vocabulário do dia a dia",
    "spelling": "treinar a escrita das palavras mais comuns",
    "word_order": "praticar a ordem das palavras na frase",
    "pronunciation": "treinar a pronúncia falando mais",
}
_DEFAULT_GOAL = "manter a prática diária e subir de nível"


@router.get("/learners/{user_id}")
async def get_learner(user_id: str, repository: RepositoryDep) -> LearnerProfileOut:
    learner = await repository.get_or_create(user_id)
    return LearnerProfileOut.model_validate(learner, from_attributes=True)


@router.patch("/learners/{user_id}/preferences")
async def patch_preferences(
    user_id: str, body: PreferencesIn, repository: RepositoryDep
) -> LearnerProfileOut:
    learner = await repository.get_or_create(user_id)
    learner = learner.model_copy(update={"voice_replies": body.voice_replies})
    await repository.save_profile(learner)
    return LearnerProfileOut.model_validate(learner, from_attributes=True)


@router.get("/learners/{user_id}/progress")
async def get_progress(user_id: str, repository: RepositoryDep) -> ProgressOut:
    learner = await repository.get_or_create(user_id)
    counts = await repository.mistake_counts(user_id)
    top = max(counts, key=lambda category: counts[category]) if counts else None
    return ProgressOut(
        level=learner.level,
        streak_days=learner.streak_days,
        mistakes_by_category=counts,
        next_goal=_GOAL_BY_CATEGORY.get(top, _DEFAULT_GOAL) if top else _DEFAULT_GOAL,
    )
