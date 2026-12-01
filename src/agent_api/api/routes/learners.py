from fastapi import APIRouter, Depends, HTTPException, status

from agent_api.alphabet.curriculum import curriculum, has_alphabet_track
from agent_api.api.deps import RepositoryDep, require_internal_key
from agent_api.db.repository import LearnerRepository
from agent_api.domain.languages import LANGUAGES, Language
from agent_api.domain.levels import CefrLevel
from agent_api.domain.models import LearnerProfile
from agent_api.schemas.learner import LearnerProfileOut, PreferencesIn, ProgressOut

router = APIRouter(tags=["learners"], dependencies=[Depends(require_internal_key)])

# Meta simples por categoria de erro mais frequente; sem LLM.
_GOAL_BY_CATEGORY = {
    "grammar": "dominar a gramática básica (tempos verbais e estrutura da frase)",
    "vocabulary": "ampliar o vocabulário do dia a dia",
    "spelling": "treinar a escrita (acentos, caracteres e palavras comuns)",
    "word_order": "praticar a ordem das palavras na frase",
    "pronunciation": "treinar a pronúncia falando mais",
}
_DEFAULT_GOAL = "manter a prática diária e subir de nível"
_NO_LANGUAGE_GOAL = "escolher um idioma com /idioma"


async def _active_profile(repository: LearnerRepository, user_id: str) -> LearnerProfile:
    language = await repository.get_active_language(user_id)
    if language is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no active language; use /idioma")

    return await repository.get_or_create(user_id, language)


@router.get("/learners/{user_id}")
async def get_learner(user_id: str, repository: RepositoryDep) -> LearnerProfileOut:
    learner = await _active_profile(repository, user_id)

    return LearnerProfileOut.model_validate(learner, from_attributes=True)


@router.patch("/learners/{user_id}/preferences")
async def patch_preferences(
    user_id: str, body: PreferencesIn, repository: RepositoryDep
) -> PreferencesIn:
    await repository.set_voice_replies(user_id, body.voice_replies)

    return body


@router.get("/learners/{user_id}/progress")
async def get_progress(user_id: str, repository: RepositoryDep) -> ProgressOut:
    language: Language | None = await repository.get_active_language(user_id)
    if language is None:
        return ProgressOut(
            language_label="nenhum idioma escolhido",
            level=CefrLevel.A1,
            streak_days=0,
            mistakes_by_category={},
            next_goal=_NO_LANGUAGE_GOAL,
        )
    learner = await repository.get_or_create(user_id, language)
    counts = await repository.mistake_counts(user_id, language)
    top = max(counts, key=lambda category: counts[category]) if counts else None
    alphabet_progress = (
        f"{learner.alphabet_learned}/{len(curriculum(language))}"
        if has_alphabet_track(language)
        else None
    )

    return ProgressOut(
        alphabet_progress=alphabet_progress,
        language_label=LANGUAGES[language].label,
        level=learner.level,
        streak_days=learner.streak_days,
        mistakes_by_category=counts,
        next_goal=_GOAL_BY_CATEGORY.get(top, _DEFAULT_GOAL) if top else _DEFAULT_GOAL,
    )
