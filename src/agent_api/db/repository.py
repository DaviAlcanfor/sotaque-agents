from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from agent_api.db.tables import LearnerRow, MissionRow, ReviewCardRow
from agent_api.domain.levels import CefrLevel, Interest
from agent_api.domain.models import (
    LearnerProfile,
    Mission,
    MistakeCategory,
    ReviewCard,
)


class LearnerRepository(Protocol):
    async def get_or_create(self, user_id: str) -> LearnerProfile: ...
    async def save_profile(self, profile: LearnerProfile) -> None: ...
    async def list_onboarded_ids(self) -> list[str]: ...
    async def add_cards(self, cards: Sequence[ReviewCard]) -> None: ...
    async def get_card(self, card_id: int) -> ReviewCard | None: ...
    async def next_due_card(self, user_id: str, now: datetime) -> ReviewCard | None: ...
    async def update_card(self, card: ReviewCard) -> None: ...
    async def mistake_counts(self, user_id: str) -> dict[str, int]: ...
    async def add_mission(self, user_id: str, day: date, mission: Mission) -> None: ...
    async def complete_open_mission(self, user_id: str, day: date) -> bool: ...


def _csv(items: Sequence[str]) -> str:
    return ",".join(items)


def _utc(value: datetime) -> datetime:
    """SQLite devolve datetimes sem fuso; Postgres devolve com fuso. Normaliza para UTC."""
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _to_profile(row: LearnerRow) -> LearnerProfile:
    return LearnerProfile(
        user_id=row.user_id,
        display_name=row.display_name,
        level=CefrLevel(row.level),
        interests=[Interest(i) for i in row.interests.split(",") if i],
        onboarded=row.onboarded,
        voice_replies=row.voice_replies,
        streak_days=row.streak_days,
        last_mission_date=row.last_mission_date,
    )


def _to_card(row: ReviewCardRow) -> ReviewCard:
    category: MistakeCategory = row.category  # type: ignore[assignment]  # só gravamos valores válidos
    return ReviewCard(
        card_id=row.card_id,
        user_id=row.user_id,
        front=row.front,
        back=row.back,
        category=category,
        box=row.box,
        due_at=_utc(row.due_at),
    )


class SqlLearnerRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def get_or_create(self, user_id: str) -> LearnerProfile:
        async with self._sessions() as session:
            row = await session.get(LearnerRow, user_id)
            if row is None:
                row = LearnerRow(user_id=user_id)
                session.add(row)
                await session.commit()
                await session.refresh(row)
            return _to_profile(row)

    async def save_profile(self, profile: LearnerProfile) -> None:
        async with self._sessions() as session:
            row = await session.get(LearnerRow, profile.user_id) or LearnerRow(
                user_id=profile.user_id
            )
            row.display_name = profile.display_name
            row.level = profile.level.value
            row.interests = _csv([i.value for i in profile.interests])
            row.onboarded = profile.onboarded
            row.voice_replies = profile.voice_replies
            row.streak_days = profile.streak_days
            row.last_mission_date = profile.last_mission_date
            session.add(row)
            await session.commit()

    async def list_onboarded_ids(self) -> list[str]:
        async with self._sessions() as session:
            result = await session.scalars(
                select(LearnerRow.user_id).where(LearnerRow.onboarded.is_(True))
            )
            return list(result)

    async def add_cards(self, cards: Sequence[ReviewCard]) -> None:
        async with self._sessions() as session:
            session.add_all(
                ReviewCardRow(
                    user_id=c.user_id,
                    front=c.front,
                    back=c.back,
                    category=c.category,
                    box=c.box,
                    due_at=c.due_at,
                )
                for c in cards
            )
            await session.commit()

    async def get_card(self, card_id: int) -> ReviewCard | None:
        async with self._sessions() as session:
            row = await session.get(ReviewCardRow, card_id)
            return _to_card(row) if row else None

    async def next_due_card(self, user_id: str, now: datetime) -> ReviewCard | None:
        async with self._sessions() as session:
            row = await session.scalar(
                select(ReviewCardRow)
                .where(ReviewCardRow.user_id == user_id, ReviewCardRow.due_at <= now)
                .order_by(ReviewCardRow.due_at)
                .limit(1)
            )
            return _to_card(row) if row else None

    async def update_card(self, card: ReviewCard) -> None:
        if card.card_id is None:
            raise ValueError("update_card exige card_id")
        async with self._sessions() as session:
            row = await session.get(ReviewCardRow, card.card_id)
            if row is None:
                raise ValueError(f"cartão {card.card_id} não existe")
            row.box = card.box
            row.due_at = card.due_at
            await session.commit()

    async def mistake_counts(self, user_id: str) -> dict[str, int]:
        async with self._sessions() as session:
            result = await session.execute(
                select(ReviewCardRow.category, func.count())
                .where(ReviewCardRow.user_id == user_id)
                .group_by(ReviewCardRow.category)
            )
            return {category: count for category, count in result.all()}

    async def add_mission(self, user_id: str, day: date, mission: Mission) -> None:
        async with self._sessions() as session:
            session.add(
                MissionRow(
                    user_id=user_id,
                    day=day,
                    title=mission.title,
                    task_en=mission.task_en,
                    hint_pt=mission.hint_pt,
                    target_words=_csv(mission.target_words),
                )
            )
            await session.commit()

    async def complete_open_mission(self, user_id: str, day: date) -> bool:
        """Marca a missão do dia como respondida. False se não havia missão aberta."""
        async with self._sessions() as session:
            row = await session.scalar(
                select(MissionRow)
                .where(
                    MissionRow.user_id == user_id,
                    MissionRow.day == day,
                    MissionRow.answered.is_(False),
                )
                .limit(1)
            )
            if row is None:
                return False
            row.answered = True
            await session.commit()
            return True
