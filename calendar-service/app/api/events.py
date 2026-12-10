from datetime import date

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError

from app.dependencies import DB, UserId
from app.repositories.events import EventsRepo
from app.schemas.events import EventCreateSchema, EventOutSchema, EventUpdateSchema, check_interval

router = APIRouter(prefix="/events", tags=["events"])

MAX_RANGE_DAYS = 366
MAX_EVENTS_PER_DAY = 50
NOT_FOUND = "Событие не найдено"
BAD_INTERVAL = "Время окончания должно быть позже начала (событие не может заканчиваться раньше, чем начинается)"

# TODO добавить во фронт поиск событий по определенному времени
@router.get("/", response_model=list[EventOutSchema])
async def list_events(
    user_id: UserId,
    db: DB,
    start: date = Query(description="Начало периода (включительно)"),
    end: date = Query(description="Конец периода (включительно)"),
):
    if end < start:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Конец периода раньше начала")
    if (end - start).days > MAX_RANGE_DAYS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Период не длиннее {MAX_RANGE_DAYS} дней",
        )
    return await EventsRepo.list_range(user_id=user_id, start=start, end=end, db=db)


@router.post("/", response_model=EventOutSchema, status_code=status.HTTP_201_CREATED)
async def create_event(data: EventCreateSchema, user_id: UserId, db: DB):
    if await EventsRepo.count_on_day(user_id, data.event_date, db) >= MAX_EVENTS_PER_DAY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Не больше {MAX_EVENTS_PER_DAY} событий в день",
        )
    try:
        return await EventsRepo.create(user_id=user_id, data=data.model_dump(), db=db)
    except IntegrityError: 
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=BAD_INTERVAL)


@router.patch("/{event_id}", response_model=EventOutSchema)
async def update_event(event_id: int, data: EventUpdateSchema, user_id: UserId, db: DB):
    event = await EventsRepo.get(user_id=user_id, event_id=event_id, db=db)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)

    changes = data.model_dump(exclude_unset=True)

    if "start_time" in changes or "end_time" in changes:
        start = changes.get("start_time", event.start_time)
        end = changes.get("end_time", event.end_time)
        if "start_time" in changes and start is None:
            end, changes["end_time"] = None, None  # убрали начало конец теряет смысл
        try:
            check_interval(start, end)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    new_day = changes.get("event_date")
    if new_day and new_day != event.event_date:
        if await EventsRepo.count_on_day(user_id, new_day, db) >= MAX_EVENTS_PER_DAY:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Не больше {MAX_EVENTS_PER_DAY} событий в день",
            )
    try:
        return await EventsRepo.update(event=event, changes=changes, db=db)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=BAD_INTERVAL)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(event_id: int, user_id: UserId, db: DB) -> None:
    event = await EventsRepo.get(user_id=user_id, event_id=event_id, db=db)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)
    await EventsRepo.delete(event=event, db=db)
