from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Final

from agent_api.domain.models import LearnerProfile, Mistake, ReviewCard

FIRST_BOX: Final = 1
LAST_BOX: Final = 5
LEECH_LAPSES: Final = 3  # a cada 3 erros no mesmo cartão, vale um macete
BOX_INTERVALS: Final[dict[int, timedelta]] = {
    1: timedelta(days=1),
    2: timedelta(days=2),
    3: timedelta(days=4),
    4: timedelta(days=7),
    5: timedelta(days=15),
}


def schedule_next(card: ReviewCard, *, correct: bool, now: datetime) -> ReviewCard:
    """Acertou sobe uma caixa; errou volta para a primeira."""
    box = min(card.box + 1, LAST_BOX) if correct else FIRST_BOX
    lapses = card.lapses if correct else card.lapses + 1

    return card.model_copy(
        update={"box": box, "lapses": lapses, "due_at": now + BOX_INTERVALS[box]}
    )


def needs_mnemonic(card: ReviewCard) -> bool:
    return card.lapses > 0 and card.lapses % LEECH_LAPSES == 0


def cards_from_mistakes(
    learner: LearnerProfile, mistakes: Sequence[Mistake], now: datetime
) -> list[ReviewCard]:
    return [
        ReviewCard(
            user_id=learner.user_id,
            language=learner.language,
            front=f'Corrija: "{m.original}"',
            back=m.corrected,
            category=m.category,
            due_at=now + BOX_INTERVALS[FIRST_BOX],
        )
        for m in mistakes
    ]
