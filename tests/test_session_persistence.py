from agent_api.db.repository import SqlLearnerRepository
from agent_api.domain.languages import Language
from agent_api.domain.pending import ChatLine, Pending, QuizState


async def test_pending_roundtrip_and_default(repo: SqlLearnerRepository) -> None:
    await repo.get_or_create("u", Language.FR)
    assert await repo.get_pending("u", Language.FR) == Pending()
    pending = Pending(quiz=QuizState(card_id=1, correct="B", answer="x", left=2, score=1))
    await repo.set_pending("u", Language.FR, pending)
    assert await repo.get_pending("u", Language.FR) == pending
    assert await repo.get_pending("u", Language.EN) == Pending()  # por idioma


async def test_recent_chat_keeps_order_and_window(repo: SqlLearnerRepository) -> None:
    await repo.get_or_create("u", Language.FR)
    lines = [ChatLine(role="user" if i % 2 == 0 else "assistant", text=str(i)) for i in range(6)]
    await repo.add_chat("u", Language.FR, lines)
    assert await repo.recent_chat("u", Language.FR, 4) == lines[2:]
    assert await repo.recent_chat("u", Language.ZH, 4) == []
