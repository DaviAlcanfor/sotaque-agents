from datetime import UTC, date, datetime, timedelta

from agent_api.domain.languages import Language
from agent_api.domain.models import ReviewCard
from agent_api.domain.srs import LAST_BOX, schedule_next
from agent_api.domain.streak import next_streak

NOW = datetime(2026, 11, 20, tzinfo=UTC)


def _card(box: int) -> ReviewCard:
    return ReviewCard(user_id="u1", language=Language.FR, front="f", back="b", box=box, due_at=NOW)


def test_correct_answer_moves_card_up() -> None:
    assert schedule_next(_card(2), correct=True, now=NOW).box == 3


def test_wrong_answer_resets_to_first_box() -> None:
    card = schedule_next(_card(4), correct=False, now=NOW)
    assert card.box == 1
    assert card.due_at == NOW + timedelta(days=1)


def test_box_never_exceeds_last() -> None:
    assert schedule_next(_card(LAST_BOX), correct=True, now=NOW).box == LAST_BOX


def test_streak_rules() -> None:
    today = date(2026, 11, 20)
    assert next_streak(3, today, today) == 3  # mesmo dia não conta de novo
    assert next_streak(3, date(2026, 11, 19), today) == 4  # dia seguinte soma
    assert next_streak(3, date(2026, 11, 10), today) == 1  # quebrou
    assert next_streak(0, None, today) == 1
