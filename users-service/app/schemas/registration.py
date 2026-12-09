from datetime import date, datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=32,
        pattern=r"^[A-Za-z0-9_]+$",
    ),
]


class RegistrationSchema(BaseModel):
    username: Username = Field(
        description="3–32 символа: латинские буквы, цифры и _ (регистр важен)"
    )
    password: str = Field(min_length=8, max_length=72, description="8–72 символа")

    @field_validator("password")
    @classmethod
    def password_rules(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Пароль слишком длинный (максимум 72 байта)")
        if value.strip() != value:
            raise ValueError("Пароль не должен начинаться или заканчиваться пробелом")
        if value.isdigit() or value.isalpha():
            raise ValueError("Пароль должен содержать и буквы, и цифры")
        return value


class UserOutSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    created_at: datetime


class OnboardRequestSchema(BaseModel):
    birth_date: date
    interests: list[str] = Field(min_length=1, max_length=20)
    timezone: str = Field(default="UTC", max_length=64)
    locale: str = Field(default="ru", max_length=16)
    goal: str | None = Field(default=None, max_length=255)

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date) -> date:
        if value >= date.today():
            raise ValueError("Дата рождения должна быть в прошлом")
        return value

    @field_validator("interests")
    @classmethod
    def normalize_interests(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value if item.strip()]
        unique = list(dict.fromkeys(cleaned))
        if not unique:
            raise ValueError("Укажите хотя бы один интерес")
        return unique


class OnboardingResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    birth_date: date
    age: int
    zodiac_sign: str
    interests: list[str]
    timezone: str
    locale: str
    goal: str | None
    completed_at: datetime