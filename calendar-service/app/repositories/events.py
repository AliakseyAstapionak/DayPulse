from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.events import EventModel


class EventsRepo:
    @staticmethod
    async def list_range(user_id: int, start: date, end: date, db: AsyncSession) -> list[EventModel]:
        query = (
            select(EventModel)
            .where(
                EventModel.user_id == user_id,
                EventModel.event_date >= start,
                EventModel.event_date <= end,
            )
            .order_by(EventModel.event_date, EventModel.start_time.nulls_first(), EventModel.id)
        )
        return list((await db.scalars(query)).all())

    @staticmethod
    async def count_on_day(user_id: int, day: date, db: AsyncSession) -> int:
        query = select(func.count()).where(EventModel.user_id == user_id, EventModel.event_date == day)
        return await db.scalar(query) or 0

    @staticmethod
    async def get(user_id: int, event_id: int, db: AsyncSession) -> EventModel | None:
        query = select(EventModel).where(EventModel.id == event_id, EventModel.user_id == user_id)
        return await db.scalar(query)

    @staticmethod
    async def create(user_id: int, data: dict, db: AsyncSession) -> EventModel:
        event = EventModel(user_id=user_id, **data)
        db.add(event)
        await db.commit()
        await db.refresh(event)
        return event

    @staticmethod
    async def update(event: EventModel, changes: dict, db: AsyncSession) -> EventModel:
        for key, value in changes.items():
            setattr(event, key, value)
        await db.commit()
        await db.refresh(event)
        return event

    @staticmethod
    async def delete(event: EventModel, db: AsyncSession) -> None:
        await db.delete(event)
        await db.commit()
