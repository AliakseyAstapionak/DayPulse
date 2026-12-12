from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, SmallInteger, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class TarotDrawModel(Base):

    __tablename__ = "tarot_draws"
    __table_args__ = (UniqueConstraint("user_id", "day", name="uq_tarot_draws_user_day"),)

    user_id: Mapped[int] = mapped_column(index=True)  # id из users-service (без FK: другая БД)
    day: Mapped[date] = mapped_column(Date)  # день, на который вытянута карта (выбранный в календаре)
    number: Mapped[int] = mapped_column(SmallInteger)  # индекс карты в `CARDS`
    reversed: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
