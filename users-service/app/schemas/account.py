from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.registration import Password, Username, check_birth_date, clean_interest


class AccountUpdateSchema(BaseModel):
    """PATCH /me: меняются только переданные поля (имя и/или дата рождения)."""

    model_config = ConfigDict(extra="forbid")  # опечатка в имени поля = 422

    username: Username | None = None
    birth_date: date | None = None

    _birth = field_validator("birth_date")(check_birth_date)

    @model_validator(mode="after")
    def at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("Передайте хотя бы одно поле для изменения")
        for name in ("username", "birth_date"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"Поле «{name}» нельзя очистить")
        return self


class ChangePasswordSchema(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: Password


class AddInterestSchema(BaseModel):
    name: str = Field(max_length=100)

    _name = field_validator("name")(clean_interest)


class InterestsSchema(BaseModel):
    interests: list[str]
