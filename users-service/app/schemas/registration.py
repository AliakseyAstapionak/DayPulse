import re
from datetime import date, datetime
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from app.utils.profile import calculate_age

MAX_AGE_YEARS = 120
MAX_INTERESTS = 20
MAX_INTEREST_LEN = 40
LOCALE_RE = re.compile(r"^[a-z]{2}(-[A-Z]{2})?$")


def validate_password(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Пароль слишком длинный (максимум 72 байта)")
    if value.strip() != value:
        raise ValueError("Пароль не должен начинаться или заканчиваться пробелом")
    if value.isdigit() or value.isalpha():
        raise ValueError("Пароль должен содержать и буквы, и цифры")
    return value


def check_birth_date(value: date | None) -> date | None:
    if value is None:
        return None
    if value >= date.today():
        raise ValueError("Дата рождения должна быть в прошлом")
    if calculate_age(value) > MAX_AGE_YEARS:
        raise ValueError(f"Возраст не может быть больше {MAX_AGE_YEARS} лет")
    return value


def check_timezone(value: str | None) -> str | None:
    if value is None:
        return None
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("Неизвестный часовой пояс")
    return value


def check_locale(value: str | None) -> str | None:
    if value is None:
        return None
    if not LOCALE_RE.match(value):
        raise ValueError("Некорректный код языка")
    return value


def clean_interest(value: str) -> str:
    """Один интерес: без пробелов по краям, 1–40 символов, без «/» (он попадает в URL)."""
    value = value.strip()
    if not value:
        raise ValueError("Интерес не может быть пустым")
    if len(value) > MAX_INTEREST_LEN:
        raise ValueError(f"Интерес не длиннее {MAX_INTEREST_LEN} символов")
    if "/" in value:
        raise ValueError("Интерес не должен содержать «/»")
    return value


def clean_interests(value: list[str] | None) -> list[str] | None:
    if value is None:
        return None
    unique = list(dict.fromkeys(clean_interest(i) for i in value if i.strip()))
    if not unique:
        raise ValueError("Укажите хотя бы один интерес")
    return unique


def clean_goal(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None  

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=32,
        pattern=r"^[A-Za-z0-9_]+$",
    ),
]

Password = Annotated[
    str,
    Field(min_length=8, max_length=72, description="8–72 символа, буквы и цифры"),
    AfterValidator(validate_password),
]


class RegistrationSchema(BaseModel):
    username: Username = Field(
        description="3–32 символа: латинские буквы, цифры и _ (регистр важен)"
    )
    password: Password


class UserOutSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    created_at: datetime


class OnboardRequestSchema(BaseModel):
    birth_date: date
    interests: list[str] = Field(min_length=1, max_length=MAX_INTERESTS)
    timezone: str = Field(default="UTC", max_length=64)
    locale: str = Field(default="ru", max_length=16)
    goal: str | None = Field(default=None, max_length=255)

    _birth = field_validator("birth_date")(check_birth_date)
    _interests = field_validator("interests")(clean_interests)
    _tz = field_validator("timezone")(check_timezone)
    _locale = field_validator("locale")(check_locale)
    _goal = field_validator("goal")(clean_goal)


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
