from datetime import date
from typing import Annotated

from pydantic import BaseModel, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class HabitCreateSchema(BaseModel):
    name: Name


class HabitOutSchema(BaseModel):
    id: int
    name: str
    streak: int
    done_dates: list[date]
