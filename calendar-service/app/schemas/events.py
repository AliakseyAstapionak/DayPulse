from datetime import date, datetime, time
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

MIN_YEAR, MAX_YEAR = 2000, 2100

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


def check_event_date(value: date | None) -> date | None:
    if value is not None and not MIN_YEAR <= value.year <= MAX_YEAR:
        raise ValueError(f"Год должен быть от {MIN_YEAR} до {MAX_YEAR}")
    return value


def check_interval(start: time | None, end: time | None) -> None:
    """Интервал внутри одного дня: конец только вместе с началом и строго позже него."""
    if end is None:
        return
    if start is None:
        raise ValueError("Укажите время начала")
    if end <= start:
        raise ValueError("Время окончания должно быть позже начала (событие не может заканчиваться раньше, чем начинается)")


def clean_notes(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None


class EventCreateSchema(BaseModel):
    title: Title
    event_date: date
    start_time: time | None = None
    end_time: time | None = None
    notes: str | None = Field(default=None, max_length=255)

    _date = field_validator("event_date")(check_event_date)
    _notes = field_validator("notes")(clean_notes)

    @model_validator(mode="after")
    def check_times(self):
        check_interval(self.start_time, self.end_time)
        return self


class EventUpdateSchema(BaseModel):
    """PATCH: меняются только переданные поля."""

    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    event_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    notes: str | None = Field(default=None, max_length=255)

    _date = field_validator("event_date")(check_event_date)
    _notes = field_validator("notes")(clean_notes)

    @model_validator(mode="after")
    def check_fields(self):
        if not self.model_fields_set:
            raise ValueError("Передайте хотя бы одно поле для изменения")
        for name in ("title", "event_date"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"Поле «{name}» нельзя очистить")
        if "start_time" in self.model_fields_set and "end_time" in self.model_fields_set:
            check_interval(self.start_time, self.end_time)  # если пришли оба; иначе проверка в API с учётом сохранённых значений
        return self


class EventOutSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    event_date: date
    start_time: time | None
    end_time: time | None
    notes: str | None
    created_at: datetime
