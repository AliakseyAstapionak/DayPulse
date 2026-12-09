from datetime import datetime, date

from sqlalchemy import DateTime, Date, String, func, false, Boolean, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.utils.profile import calculate_age, get_zodiac_sign
from .base import Base


class UsersModel(Base):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    hashed_pwd: Mapped[str] = mapped_column(String(60)) 
    is_onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False,server_default=false(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    onboarding: Mapped["UserOnboarding | None"] = relationship(back_populates="user", uselist=False)



class UserOnboarding(Base):
    __tablename__ = "user_onboarding"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    interests: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    timezone: Mapped[str] = mapped_column(
        String(64),
        default="UTC",
        server_default="UTC",
        nullable=False,
    )
    locale: Mapped[str] = mapped_column(
        String(16),
        default="ru",
        server_default="ru",
        nullable=False,
    )
    goal: Mapped[str | None] = mapped_column(String(255), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        nullable=False,
    )

    @property
    def age(self) -> int:
        return calculate_age(self.birth_date)

    @property
    def zodiac_sign(self) -> str:
        return get_zodiac_sign(self.birth_date)

    user: Mapped["UsersModel"] = relationship(back_populates="onboarding")