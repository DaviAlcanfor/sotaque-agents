from datetime import date, datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class LearnerRow(Base):
    __tablename__ = "learners"
    user_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    display_name: Mapped[str] = mapped_column(default="")
    level: Mapped[str] = mapped_column(String(2), default="A1")
    interests: Mapped[str] = mapped_column(default="")  # CSV simples no MVP
    onboarded: Mapped[bool] = mapped_column(default=False)
    voice_replies: Mapped[bool] = mapped_column(default=False)
    streak_days: Mapped[int] = mapped_column(default=0)
    last_mission_date: Mapped[date | None] = mapped_column(default=None)


class ReviewCardRow(Base):
    __tablename__ = "review_cards"
    card_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learners.user_id"), index=True)
    front: Mapped[str]
    back: Mapped[str]
    category: Mapped[str] = mapped_column(String(20))
    box: Mapped[int] = mapped_column(default=1)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class MissionRow(Base):
    __tablename__ = "missions"
    mission_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learners.user_id"), index=True)
    day: Mapped[date]
    title: Mapped[str]
    task_en: Mapped[str]
    hint_pt: Mapped[str]
    target_words: Mapped[str] = mapped_column(default="")  # CSV simples no MVP
    answered: Mapped[bool] = mapped_column(default=False)
