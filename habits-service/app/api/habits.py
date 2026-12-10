from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError

from app.dependencies import DB, UserId
from app.repositories.habits import HabitsRepo, utc_today
from app.schemas.habits import HabitCreateSchema, HabitOutSchema
from app.utils import HISTORY_DAYS

router = APIRouter(prefix="/habits", tags=["habits"])

MAX_HABITS = 20
NOT_FOUND = "Привычка не найдена"
NAME_TAKEN = "Такая привычка уже есть"


def check_day(day: date) -> None:
    today = utc_today()
    if day > today:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нельзя отметить день в будущем")
    if day < today - timedelta(days=HISTORY_DAYS):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Этот день слишком давно")


async def get_habit_or_404(user_id: int, habit_id: int, db: DB):
    habit = await HabitsRepo.get(user_id=user_id, habit_id=habit_id, db=db)
    if habit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)
    return habit


@router.get("/", response_model=list[HabitOutSchema])
async def list_habits(user_id: UserId, db: DB):
    return await HabitsRepo.list_for_user(user_id=user_id, db=db)


@router.post("/", response_model=HabitOutSchema, status_code=status.HTTP_201_CREATED)
async def create_habit(data: HabitCreateSchema, user_id: UserId, db: DB):
    if await HabitsRepo.count(user_id, db) >= MAX_HABITS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Можно завести не больше {MAX_HABITS} привычек",
        )
    if await HabitsRepo.existing_name(user_id, data.name, db):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=NAME_TAKEN)
    try:
        habit = await HabitsRepo.create(user_id=user_id, name=data.name, db=db)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=NAME_TAKEN)
    return HabitOutSchema(id=habit.id, name=habit.name, streak=0, done_dates=[])


@router.delete("/{habit_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_habit(habit_id: int, user_id: UserId, db: DB) -> None:
    habit = await get_habit_or_404(user_id, habit_id, db)
    await HabitsRepo.delete(habit=habit, db=db)


@router.put("/{habit_id}/days/{day}", response_model=HabitOutSchema)
async def mark_day(habit_id: int, day: date, user_id: UserId, db: DB):
    habit = await get_habit_or_404(user_id, habit_id, db)
    check_day(day)
    await HabitsRepo.mark(habit_id=habit.id, day=day, db=db)
    return (await HabitsRepo.with_stats([habit], db))[0]


@router.delete("/{habit_id}/days/{day}", response_model=HabitOutSchema)
async def unmark_day(habit_id: int, day: date, user_id: UserId, db: DB):
    habit = await get_habit_or_404(user_id, habit_id, db)
    await HabitsRepo.unmark(habit_id=habit.id, day=day, db=db)
    return (await HabitsRepo.with_stats([habit], db))[0]
