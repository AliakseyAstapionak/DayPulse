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
    async def get_onboarding(
        user_id: int, db: AsyncSession, for_update: bool = False
    ) -> UserOnboarding | None:
        query = select(UserOnboarding).where(UserOnboarding.user_id == user_id)
        if for_update:
            query = query.with_for_update()  # блокируем строку: два запроса не затрут друг друга
        return await db.scalar(query)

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

    @staticmethod
    async def update_account(
        db: AsyncSession, user: UsersModel, onboarding: UserOnboarding | None, changes: dict
    ) -> None:
        if "username" in changes:
            user.username = changes["username"]
        if "birth_date" in changes and onboarding is not None:
            onboarding.birth_date = changes["birth_date"]
        await db.commit()  # IntegrityError при гонке за имя ловим в эндпоинте
        await db.refresh(user)
        if onboarding is not None:
            await db.refresh(onboarding)

    @staticmethod
    async def change_password(db: AsyncSession, user: UsersModel, hashed_pwd: str) -> None:
        user.hashed_pwd = hashed_pwd
        await db.commit()

    @staticmethod
    async def set_interests(
        db: AsyncSession, onboarding: UserOnboarding, interests: list[str]
    ) -> list[str]:
        onboarding.interests = interests  # присваиваем новый список, а не меняем на месте
        await db.commit()
        return interests
