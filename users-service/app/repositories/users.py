from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.users import UsersModel, UserOnboarding
from datetime import date

class UsersRepo:
    @staticmethod
    async def existing_username(username: str, db: AsyncSession) -> bool:
        query = select(select(UsersModel.id).where(UsersModel.username == username).exists())
        return bool(await db.scalar(query))

    @staticmethod
    async def create(username: str, hashed_pwd: str, db: AsyncSession) -> UsersModel:
        user = UsersModel(username=username, hashed_pwd=hashed_pwd)
        db.add(user)
        await db.commit()  # IntegrityError при дубликате ловим в эндпоинте
        await db.refresh(user)
        return user

    @staticmethod
    async def get_by_username(username: str, db: AsyncSession) -> UsersModel | None:
        return await db.scalar(select(UsersModel).where(UsersModel.username == username))

    @staticmethod
    async def get_by_id(user_id: int, db: AsyncSession) -> UsersModel | None:
        return await db.get(UsersModel, user_id)

    @staticmethod
    async def complete_onboarding(
        db: AsyncSession,
        user: UsersModel,
        birth_date: date,
        interests: list[str],
        timezone: str = "UTC",
        locale: str = "ru",
        goal: str | None = None,
    ) -> UserOnboarding:
        onboarding = UserOnboarding(
            user_id=user.id,
            birth_date=birth_date,
            interests=interests,
            timezone=timezone,
            locale=locale,
            goal=goal,
        )
        user.is_onboarding_completed = True

        db.add(onboarding)
        await db.commit()
        await db.refresh(onboarding)
        await db.refresh(user)
        return onboarding
