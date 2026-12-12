from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tarot import TarotDrawModel as M


class TarotRepo:

    @staticmethod
    async def get(user_id: int, day: date, db: AsyncSession) -> M | None:
        return await db.scalar(select(M).where(M.user_id == user_id, M.day == day))

    @staticmethod
    async def draw(user_id: int, day: date, number: int, reverse: bool, db: AsyncSession) -> tuple[M, bool]:
        """Сохраняет карту на день, если её ещё нет; возвращает `(карта, создана_сейчас)`.

        Уникальность `(user_id, day)` делает правило безопасным и при одновременных запросах:
        проигравший запрос ничего не вставит и получит уже сохранённую карту.
        """
        stmt = (
            insert(M)
            .values(user_id=user_id, day=day, number=number, reversed=reverse)
            .on_conflict_do_nothing(constraint="uq_tarot_draws_user_day")
            .returning(M)
        )
        row = (await db.execute(stmt)).scalar_one_or_none()
        await db.commit()
        if row is not None:
            return row, True
        return await TarotRepo.get(user_id, day, db), False
