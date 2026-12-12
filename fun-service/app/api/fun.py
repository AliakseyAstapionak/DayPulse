import hashlib
import random
from datetime import date

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.data.day import AREAS, COLORS, INTENTIONS, MOODS, OPENERS, SIGNS
from app.data.tarot import CARDS
from app.dependencies import DB, UserId
from app.repositories.tarot import TarotRepo

router = APIRouter(prefix="/fun", tags=["fun"])

MIN_YEAR, MAX_YEAR = 2000, 2100  # как в календаре
DICE_SIDES = (4, 6, 8, 10, 12, 20)
MAX_DICE = 6


def seeded(*parts: str) -> random.Random:
    digest = hashlib.sha256("|".join(parts).encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


class HoroscopeSchema(BaseModel):
    text: str
    mood: str
    lucky_number: int
    lucky_color: str


class DayOutSchema(BaseModel):
    date: date
    sign: str
    intention: str
    horoscope: HoroscopeSchema


class TarotOutSchema(BaseModel):
    number: int
    name: str
    reversed: bool
    meaning: str


class TarotDayOutSchema(BaseModel):

    date: date
    card: TarotOutSchema | None
    already_drawn: bool = False


class TarotDrawInSchema(BaseModel):

    date: date


class DiceInSchema(BaseModel):
    sides: int = 6
    count: int = Field(default=1, ge=1, le=MAX_DICE)


class DiceOutSchema(BaseModel):
    sides: int
    rolls: list[int]
    total: int


@router.get("/day", response_model=DayOutSchema)
async def day_info(
    user_id: UserId,
    day: date = Query(alias="date"),
    sign: str = Query(min_length=1, max_length=20),
):
    check_year(day)
    if sign not in SIGNS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Неизвестный знак зодиака")

    iso = day.isoformat()
    # установка общая для всех на день, гороскоп зависит ещё и от знака
    intention = seeded("intention", iso).choice(INTENTIONS)
    rnd = seeded("horoscope", iso, sign)
    text = " ".join([rnd.choice(OPENERS), rnd.choice(AREAS["work"]), rnd.choice(AREAS["love"]), rnd.choice(AREAS["health"])])
    return DayOutSchema(
        date=day,
        sign=sign,
        intention=intention,
        horoscope=HoroscopeSchema(text=text, mood=rnd.choice(MOODS), lucky_number=rnd.randint(1, 99), lucky_color=rnd.choice(COLORS)),
    )


def check_year(day: date) -> None:
    if not MIN_YEAR <= day.year <= MAX_YEAR:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Год должен быть от 2000 до 2100")


def tarot_card(number: int, reverse: bool) -> TarotOutSchema:
    name, upright, flipped = CARDS[number]
    return TarotOutSchema(number=number, name=name, reversed=reverse, meaning=flipped if reverse else upright)


@router.get("/tarot", response_model=TarotDayOutSchema)
async def get_tarot(user_id: UserId, db: DB, day: date = Query(alias="date")):
    check_year(day)
    row = await TarotRepo.get(user_id, day, db)
    return TarotDayOutSchema(date=day, card=tarot_card(row.number, row.reversed) if row else None)


@router.post("/tarot", response_model=TarotDayOutSchema)
async def draw_tarot(data: TarotDrawInSchema, user_id: UserId, db: DB):
    """Вытягивает карту на день. Правило: одна карта на пользователя и день, она хранится на сервере.

    Повторный запрос на тот же день возвращает ту же карту (`already_drawn: true`); новая доступна на другой день.
    Случайная карта старших арканов, перевёрнутая с вероятностью 30%.
    """
    check_year(data.date)
    rng = random.SystemRandom()
    row, created = await TarotRepo.draw(user_id, data.date, rng.randrange(len(CARDS)), rng.random() < 0.3, db)
    return TarotDayOutSchema(date=data.date, card=tarot_card(row.number, row.reversed), already_drawn=not created)


@router.post("/dice", response_model=DiceOutSchema)
async def roll_dice(data: DiceInSchema, user_id: UserId):
    if data.sides not in DICE_SIDES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Доступны кубики: " + ", ".join(f"d{s}" for s in DICE_SIDES),
        )
    rng = random.SystemRandom()
    rolls = [rng.randint(1, data.sides) for _ in range(data.count)]
    return DiceOutSchema(sides=data.sides, rolls=rolls, total=sum(rolls))
