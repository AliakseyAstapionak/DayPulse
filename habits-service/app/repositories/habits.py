from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.habits import HabitLogModel, HabitModel
from app.schemas.habits import HabitOutSchema
from app.utils import HISTORY_DAYS, calculate_streak


def utc_today() -> date:
    return datetime.now(timezone.utc).date()


class HabitsRepo:
    @staticmethod
    async def count(user_id: int, db: AsyncSession) -> int:
        return len((await db.scalars(select(HabitModel.id).where(HabitModel.user_id == user_id))).all())

    @staticmethod
    async def existing_name(user_id: int, name: str, db: AsyncSession) -> bool:
        query = select(select(HabitModel.id).where(HabitModel.user_id == user_id, HabitModel.name == name).exists())
        return bool(await db.scalar(query))

    @staticmethod
    async def get(user_id: int, habit_id: int, db: AsyncSession) -> HabitModel | None:
        query = select(HabitModel).where(HabitModel.id == habit_id, HabitModel.user_id == user_id)
        return await db.scalar(query)

    @staticmethod
    async def create(user_id: int, name: str, db: AsyncSession) -> HabitModel:
        habit = HabitModel(user_id=user_id, name=name)
        db.add(habit)
        await db.commit()  
        await db.refresh(habit)
        return habit

    @staticmethod
    async def delete(habit: HabitModel, db: AsyncSession) -> None:
        await db.delete(habit)
        await db.commit()

    @staticmethod
    async def mark(habit_id: int, day: date, db: AsyncSession) -> None:
        stmt = insert(HabitLogModel).values(habit_id=habit_id, day=day).on_conflict_do_nothing()
        await db.execute(stmt)  # повторная отметка того же дня безопасна
        await db.commit()

    @staticmethod
    async def unmark(habit_id: int, day: date, db: AsyncSession) -> None:
        await db.execute(delete(HabitLogModel).where(HabitLogModel.habit_id == habit_id, HabitLogModel.day == day))
        await db.commit()

    @staticmethod
    async def with_stats(habits: list[HabitModel], db: AsyncSession) -> list[HabitOutSchema]:
        if not habits:
            return []
        today = utc_today()
        since = today - timedelta(days=HISTORY_DAYS)
        query = select(HabitLogModel.habit_id, HabitLogModel.day).where(
            HabitLogModel.habit_id.in_([h.id for h in habits]),
            HabitLogModel.day >= since,
        )
        days: dict[int, set[date]] = defaultdict(set)
        for habit_id, day in (await db.execute(query)).all():
            days[habit_id].add(day)
        return [
            HabitOutSchema(
                id=h.id,
                name=h.name,
                streak=calculate_streak(days[h.id], today),
                done_dates=sorted(days[h.id]),
            )
            for h in habits
        ]

    @staticmethod
    async def list_for_user(user_id: int, db: AsyncSession) -> list[HabitOutSchema]:
        query = select(HabitModel).where(HabitModel.user_id == user_id).order_by(HabitModel.id)
        habits = list((await db.scalars(query)).all())
        return await HabitsRepo.with_stats(habits, db)
