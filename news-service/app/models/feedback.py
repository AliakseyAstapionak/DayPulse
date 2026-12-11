"""Модель отметок пользователя к новостям (единственная таблица сервиса)."""
from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, SmallInteger, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class NewsFeedbackModel(Base):

    __tablename__ = "news_feedback"
    __table_args__ = (
        UniqueConstraint("user_id", "article_id", name="uq_news_feedback_user_article"),
        CheckConstraint("vote IN (1, -1)", name="ck_news_feedback_vote"),
    )

    user_id: Mapped[int] = mapped_column(index=True)  # id из users-service (без FK: другая БД)
    article_id: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(300))
    source: Mapped[str] = mapped_column(String(80))
    url: Mapped[str] = mapped_column(String(1000))
    topics: Mapped[list[str]] = mapped_column(JSON, default=list)  # темы, найденные в новости в момент отметки
    vote: Mapped[int] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
