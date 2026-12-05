from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from agent_api.db.tables import ChatMessageRow, LearnerRow, MissionRow, ReviewCardRow, UserRow
from agent_api.domain.languages import Language
from agent_api.domain.levels import CefrLevel, Interest
from agent_api.domain.models import (
    CardCategory,
    LearnerProfile,
    Mission,
    ReviewCard,
    UserPrefs,
)
from agent_api.domain.pending import ChatLine, Pending


class LearnerRepository(Protocol):
    """Persistência do aluno. `SqlLearnerRepository` é a implementação; testes usam SQLite."""

    # usuário (vale para todos os idiomas)
    async def get_prefs(self, user_id: str) -> UserPrefs: ...
    async def get_active_language(self, user_id: str) -> Language | None: ...
    async def set_active_language(self, user_id: str, language: Language) -> None: ...
    async def set_voice_replies(self, user_id: str, enabled: bool) -> None: ...
    async def set_reminder_hours(self, user_id: str, hours: list[int]) -> None: ...
    async def set_last_reminder(self, user_id: str, at: datetime) -> None: ...
    async def list_ready_user_ids(self) -> list[str]: ...

    # perfil por idioma
    async def get_or_create(self, user_id: str, language: Language) -> LearnerProfile: ...
    async def save_profile(self, profile: LearnerProfile) -> None: ...
    async def list_profiles(self, user_id: str) -> list[LearnerProfile]: ...

    # cartões de revisão
    async def add_cards(self, cards: Sequence[ReviewCard]) -> None: ...
    async def get_card(self, card_id: int) -> ReviewCard | None: ...
    async def list_cards(self, user_id: str, language: Language) -> list[ReviewCard]: ...
    async def update_card(self, card: ReviewCard) -> None: ...
    async def count_due_cards(self, user_id: str, language: Language, now: datetime) -> int: ...
    async def next_due_card(
        self, user_id: str, language: Language, now: datetime
    ) -> ReviewCard | None: ...
    async def mistake_counts(self, user_id: str, language: Language) -> dict[str, int]: ...

    # missões
    async def add_mission(
        self, user_id: str, language: Language, day: date, mission: Mission
    ) -> None: ...
    async def complete_open_mission(self, user_id: str, language: Language, day: date) -> bool: ...

    # sessão do tutor (modo pendente e histórico)
    async def get_pending(self, user_id: str, language: Language) -> Pending: ...
    async def set_pending(self, user_id: str, language: Language, pending: Pending) -> None: ...
    async def recent_chat(self, user_id: str, language: Language, limit: int) -> list[ChatLine]: ...
    async def add_chat(
        self, user_id: str, language: Language, lines: Sequence[ChatLine]
    ) -> None: ...


def _csv(items: Sequence[str]) -> str:
    return ",".join(items)


def _utc(value: datetime) -> datetime:
    """SQLite devolve datetimes sem fuso; Postgres devolve com fuso. Normaliza para UTC."""

    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _to_profile(row: LearnerRow, user: UserRow) -> LearnerProfile:
    return LearnerProfile(
        user_id=row.user_id,
        language=Language(row.language),
        display_name=row.display_name,
        level=CefrLevel(row.level),
        interests=[Interest(i) for i in row.interests.split(",") if i],
        onboarded=row.onboarded,
        voice_replies=user.voice_replies,
        streak_days=row.streak_days,
        last_mission_date=row.last_mission_date,
        alphabet_learned=row.alphabet_learned,
        exam=row.exam,
    )


def _to_card(row: ReviewCardRow) -> ReviewCard:
    category: CardCategory = row.category  # type: ignore[assignment]  # só gravamos valores válidos

    return ReviewCard(
        card_id=row.card_id,
        user_id=row.user_id,
        language=Language(row.language),
        front=row.front,
        back=row.back,
        category=category,
        symbol=row.symbol,
        box=row.box,
        lapses=row.lapses,
        due_at=_utc(row.due_at),
    )


async def _user(session: AsyncSession, user_id: str) -> UserRow:
    user = await session.get(UserRow, user_id)
    if user is None:
        user = UserRow(user_id=user_id)
        session.add(user)
        await session.flush()

    return user


class SqlLearnerRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    # ---------- usuário ----------

    async def get_prefs(self, user_id: str) -> UserPrefs:
        async with self._sessions() as session:
            user = await session.get(UserRow, user_id)
            if user is None:
                return UserPrefs()

            return UserPrefs(
                active_language=Language(user.active_language) if user.active_language else None,
                voice_replies=user.voice_replies,
                reminder_hours=[int(h) for h in user.reminder_hours.split(",") if h],
                last_reminder_at=_utc(user.last_reminder_at) if user.last_reminder_at else None,
            )

    async def get_active_language(self, user_id: str) -> Language | None:
        async with self._sessions() as session:
            user = await session.get(UserRow, user_id)

            return Language(user.active_language) if user and user.active_language else None

    async def set_active_language(self, user_id: str, language: Language) -> None:
        async with self._sessions() as session:
            (await _user(session, user_id)).active_language = language.value

            await session.commit()

    async def set_voice_replies(self, user_id: str, enabled: bool) -> None:
        async with self._sessions() as session:
            (await _user(session, user_id)).voice_replies = enabled

            await session.commit()

    async def set_reminder_hours(self, user_id: str, hours: list[int]) -> None:
        async with self._sessions() as session:
            (await _user(session, user_id)).reminder_hours = _csv([str(h) for h in hours])

            await session.commit()

    async def set_last_reminder(self, user_id: str, at: datetime) -> None:
        async with self._sessions() as session:
            (await _user(session, user_id)).last_reminder_at = at

            await session.commit()

    async def list_ready_user_ids(self) -> list[str]:
        """Usuários cujo idioma ativo já passou pelo onboarding (recebem a missão diária)."""
        async with self._sessions() as session:
            result = await session.scalars(
                select(UserRow.user_id)
                .join(
                    LearnerRow,
                    (LearnerRow.user_id == UserRow.user_id)
                    & (LearnerRow.language == UserRow.active_language),
                )
                .where(LearnerRow.onboarded.is_(True))
            )

            return list(result)

    # ---------- perfil por idioma ----------

    async def get_or_create(self, user_id: str, language: Language) -> LearnerProfile:
        """Perfil novo herda o nome de outro idioma do mesmo usuário (não pergunta de novo)."""
        async with self._sessions() as session:
            user = await _user(session, user_id)
            row = await session.get(LearnerRow, (user_id, language.value))
            if row is None:
                known_name = await session.scalar(
                    select(LearnerRow.display_name)
                    .where(LearnerRow.user_id == user_id, LearnerRow.display_name != "")
                    .limit(1)
                )
                row = LearnerRow(user_id=user_id, language=language.value)
                row.display_name = known_name or ""
                session.add(row)
            await session.commit()
            await session.refresh(row)

            return _to_profile(row, user)

    async def list_profiles(self, user_id: str) -> list[LearnerProfile]:
        """Todos os idiomas do usuário (ligar a conta do app leva todos)."""
        async with self._sessions() as session:
            user = await session.get(UserRow, user_id)
            if user is None:
                return []
            rows = await session.scalars(select(LearnerRow).where(LearnerRow.user_id == user_id))

            return [_to_profile(row, user) for row in rows]

    async def save_profile(self, profile: LearnerProfile) -> None:
        async with self._sessions() as session:
            await _user(session, profile.user_id)
            row = await session.get(LearnerRow, (profile.user_id, profile.language.value))
            if row is None:
                row = LearnerRow(user_id=profile.user_id, language=profile.language.value)
            row.display_name = profile.display_name
            row.level = profile.level.value
            row.interests = _csv([i.value for i in profile.interests])
            row.onboarded = profile.onboarded
            row.streak_days = profile.streak_days
            row.last_mission_date = profile.last_mission_date
            row.alphabet_learned = profile.alphabet_learned
            row.exam = profile.exam
            session.add(row)

            await session.commit()

    # ---------- cartões de revisão ----------

    async def add_cards(self, cards: Sequence[ReviewCard]) -> None:
        async with self._sessions() as session:
            session.add_all(
                ReviewCardRow(
                    user_id=c.user_id,
                    language=c.language.value,
                    front=c.front,
                    back=c.back,
                    category=c.category,
                    symbol=c.symbol,
                    box=c.box,
                    lapses=c.lapses,
                    due_at=c.due_at,
                )
                for c in cards
            )

            await session.commit()

    async def get_card(self, card_id: int) -> ReviewCard | None:
        async with self._sessions() as session:
            row = await session.get(ReviewCardRow, card_id)

            return _to_card(row) if row else None

    async def list_cards(self, user_id: str, language: Language) -> list[ReviewCard]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(ReviewCardRow)
                .where(ReviewCardRow.user_id == user_id, ReviewCardRow.language == language.value)
                .order_by(ReviewCardRow.card_id)
            )

            return [_to_card(row) for row in rows]

    async def update_card(self, card: ReviewCard) -> None:
        if card.card_id is None:
            raise ValueError("update_card exige card_id")

        async with self._sessions() as session:
            row = await session.get(ReviewCardRow, card.card_id)
            if row is None:
                raise ValueError(f"cartão {card.card_id} não existe")

            row.box = card.box
            row.lapses = card.lapses
            row.due_at = card.due_at

            await session.commit()

    async def count_due_cards(self, user_id: str, language: Language, now: datetime) -> int:
        async with self._sessions() as session:
            count = await session.scalar(
                select(func.count())
                .select_from(ReviewCardRow)
                .where(
                    ReviewCardRow.user_id == user_id,
                    ReviewCardRow.language == language.value,
                    ReviewCardRow.due_at <= now,
                )
            )

            return count or 0

    async def next_due_card(
        self, user_id: str, language: Language, now: datetime
    ) -> ReviewCard | None:
        async with self._sessions() as session:
            row = await session.scalar(
                select(ReviewCardRow)
                .where(
                    ReviewCardRow.user_id == user_id,
                    ReviewCardRow.language == language.value,
                    ReviewCardRow.due_at <= now,
                )
                .order_by(ReviewCardRow.due_at)
                .limit(1)
            )

            return _to_card(row) if row else None

    async def mistake_counts(self, user_id: str, language: Language) -> dict[str, int]:
        async with self._sessions() as session:
            result = await session.execute(
                select(ReviewCardRow.category, func.count())
                .where(
                    ReviewCardRow.user_id == user_id,
                    ReviewCardRow.language == language.value,
                    ReviewCardRow.category != "alphabet",  # letras vistas não são erros
                )
                .group_by(ReviewCardRow.category)
            )

            return {category: count for category, count in result.all()}

    # ---------- missões ----------

    async def add_mission(
        self, user_id: str, language: Language, day: date, mission: Mission
    ) -> None:
        async with self._sessions() as session:
            session.add(
                MissionRow(
                    user_id=user_id,
                    language=language.value,
                    day=day,
                    title=mission.title,
                    task=mission.task,
                    hint_pt=mission.hint_pt,
                    target_words=_csv(mission.target_words),
                )
            )

            await session.commit()

    async def complete_open_mission(self, user_id: str, language: Language, day: date) -> bool:
        """Marca a missão do dia como respondida. False se não havia missão aberta."""
        async with self._sessions() as session:
            row = await session.scalar(
                select(MissionRow)
                .where(
                    MissionRow.user_id == user_id,
                    MissionRow.language == language.value,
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

    # ---------- sessão do tutor (modo pendente e histórico) ----------

    async def get_pending(self, user_id: str, language: Language) -> Pending:
        async with self._sessions() as session:
            row = await session.get(LearnerRow, (user_id, language.value))

            return Pending.model_validate(row.pending) if row and row.pending else Pending()

    async def set_pending(self, user_id: str, language: Language, pending: Pending) -> None:
        async with self._sessions() as session:
            row = await session.get(LearnerRow, (user_id, language.value))
            if row is None:
                raise ValueError("set_pending exige o perfil criado")

            row.pending = pending.model_dump(mode="json")

            await session.commit()

    async def recent_chat(self, user_id: str, language: Language, limit: int) -> list[ChatLine]:
        async with self._sessions() as session:
            rows = await session.scalars(
                select(ChatMessageRow)
                .where(ChatMessageRow.user_id == user_id, ChatMessageRow.language == language.value)
                .order_by(ChatMessageRow.message_id.desc())
                .limit(limit)
            )

            return [ChatLine(role=r.role, text=r.text) for r in reversed(list(rows))]

    async def add_chat(self, user_id: str, language: Language, lines: Sequence[ChatLine]) -> None:
        async with self._sessions() as session:
            session.add_all(
                ChatMessageRow(
                    user_id=user_id, language=language.value, role=line.role, text=line.text
                )
                for line in lines
            )

            await session.commit()
