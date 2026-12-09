from pydantic import BaseModel, Field


class LoginSchema(BaseModel):
    username: str = Field(min_length=1, max_length=32)
    password: str = Field(min_length=1, max_length=128)


class LoginResponseSchema(BaseModel):
    is_onboarding_completed: bool
    token: str
