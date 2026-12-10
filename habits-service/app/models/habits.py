from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class HabitModel(Base):
    __tablename__ = "habits"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_habits_user_name"),)

    user_id: Mapped[int] = mapped_column(index=True)  # id из users-service (без FK: другая БД)
    name: Mapped[str] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class HabitLogModel(Base):

    __tablename__ = "habit_logs"
    __table_args__ = (UniqueConstraint("habit_id", "day", name="uq_habit_logs_habit_day"),)

    habit_id: Mapped[int] = mapped_column(ForeignKey("habits.id", ondelete="CASCADE"), index=True)
    day: Mapped[date] = mapped_column(Date)
