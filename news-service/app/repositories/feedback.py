"""Доступ к таблице отметок. Все методы работают в рамках одного пользователя."""
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback import NewsFeedbackModel as M

KEEP_LAST = 500  # столько последних отметок храним на пользователя


class FeedbackRepo:

    @staticmethod
    async def list_for_user(user_id: int, db: AsyncSession, limit: int = 300) -> list[M]:
        query = select(M).where(M.user_id == user_id).order_by(M.updated_at.desc(), M.id.desc()).limit(limit)
        return list((await db.scalars(query)).all())

    @staticmethod
    async def _get(user_id: int, article_id: str, db: AsyncSession) -> M | None:
        return await db.scalar(select(M).where(M.user_id == user_id, M.article_id == article_id))

    @staticmethod
    async def set_vote(user_id: int, data: dict, vote: int, db: AsyncSession) -> None:
        for _ in range(2):  # второй заход нужен, если параллельный запрос успел вставить такую же строку
            row = await FeedbackRepo._get(user_id, data["article_id"], db)
            if row is None:
                db.add(M(user_id=user_id, vote=vote, **data))
            else:
                row.vote, row.topics = vote, data["topics"]
            try:
                await db.commit()
                break
            except IntegrityError:
                await db.rollback()
        keep = select(M.id).where(M.user_id == user_id).order_by(M.updated_at.desc(), M.id.desc()).limit(KEEP_LAST)
        await db.execute(delete(M).where(M.user_id == user_id, M.id.not_in(keep)))
        await db.commit()

    @staticmethod
    async def remove_vote(user_id: int, article_id: str, db: AsyncSession) -> None:
        await db.execute(delete(M).where(M.user_id == user_id, M.article_id == article_id))
        await db.commit()

    @staticmethod
    async def clear(user_id: int, db: AsyncSession) -> None:
        await db.execute(delete(M).where(M.user_id == user_id))
        await db.commit()
