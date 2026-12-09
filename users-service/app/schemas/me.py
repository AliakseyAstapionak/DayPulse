from pydantic import BaseModel

from app.schemas.registration import OnboardingResponseSchema


class MeSchema(BaseModel):
    id: int
    username: str
    is_onboarding_completed: bool
    profile: OnboardingResponseSchema | None = None
