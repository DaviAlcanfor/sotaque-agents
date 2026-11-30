from datetime import date, datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class UserRow(Base):
    """Preferências do usuário que valem para todos os idiomas."""

    __tablename__ = "users"
    user_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    active_language: Mapped[str | None] = mapped_column(String(2), default=None)
    voice_replies: Mapped[bool] = mapped_column(default=False)
    reminder_hours: Mapped[str] = mapped_column(default="9,19")  # CSV; vazio = desligado
    last_reminder_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class LearnerRow(Base):
    """Perfil por (usuário, idioma)."""

    __tablename__ = "learners"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"), primary_key=True)
    language: Mapped[str] = mapped_column(String(2), primary_key=True)
    display_name: Mapped[str] = mapped_column(default="")
    level: Mapped[str] = mapped_column(String(2), default="A1")
    interests: Mapped[str] = mapped_column(default="")  # CSV simples no MVP
    onboarded: Mapped[bool] = mapped_column(default=False)
    streak_days: Mapped[int] = mapped_column(default=0)
    last_mission_date: Mapped[date | None] = mapped_column(default=None)
    alphabet_learned: Mapped[int] = mapped_column(default=0)
    exam: Mapped[str | None] = mapped_column(String(8), default=None)
    pending: Mapped[dict[str, object] | None] = mapped_column(JSON, default=None)


class ReviewCardRow(Base):
    __tablename__ = "review_cards"
    __table_args__ = (Index("ix_review_cards_user_language", "user_id", "language"),)
    card_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"))
    language: Mapped[str] = mapped_column(String(2))
    front: Mapped[str]
    back: Mapped[str]
    category: Mapped[str] = mapped_column(String(20))
    symbol: Mapped[str | None] = mapped_column(String(8), default=None)
    box: Mapped[int] = mapped_column(default=1)
    lapses: Mapped[int] = mapped_column(default=0)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class MissionRow(Base):
    __tablename__ = "missions"
    __table_args__ = (Index("ix_missions_user_language", "user_id", "language"),)
    mission_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"))
    language: Mapped[str] = mapped_column(String(2))
    day: Mapped[date]
    title: Mapped[str]
    task: Mapped[str]
    hint_pt: Mapped[str]
    target_words: Mapped[str] = mapped_column(default="")  # CSV simples no MVP
    answered: Mapped[bool] = mapped_column(default=False)


class ChatMessageRow(Base):
    """Histórico da conversa por (usuário, idioma): trocar de idioma não mistura o contexto."""

    __tablename__ = "chat_messages"
    __table_args__ = (Index("ix_chat_messages_user_language", "user_id", "language"),)
    message_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"))
    language: Mapped[str] = mapped_column(String(2))
    role: Mapped[str] = mapped_column(String(10))
    text: Mapped[str]
