from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.users import UserOnboarding, UsersModel
from app.password import hash_password, verify_password
from app.repositories.users import UsersRepo
from app.schemas.account import (
    AccountUpdateSchema,
    AddInterestSchema,
    ChangePasswordSchema,
    InterestsSchema,
)
from app.schemas.me import MeSchema
from app.schemas.registration import MAX_INTERESTS, OnboardingResponseSchema

router = APIRouter(prefix="/me", tags=["me"])

CurrentUser = Annotated[UsersModel, Depends(get_current_user)]
DB = Annotated[AsyncSession, Depends(get_db)]

NEED_ONBOARDING = "Сначала пройдите онбординг"
USERNAME_TAKEN = "Пользователь с таким именем уже существует!"


async def build_me(user: UsersModel, db: AsyncSession) -> MeSchema:
    onboarding = await UsersRepo.get_onboarding(user_id=user.id, db=db)
    return MeSchema(
        id=user.id,
        username=user.username,
        is_onboarding_completed=user.is_onboarding_completed,
        profile=OnboardingResponseSchema.model_validate(onboarding) if onboarding else None,
    )


async def locked_onboarding(user: UsersModel, db: AsyncSession) -> UserOnboarding:
    onboarding = await UsersRepo.get_onboarding(user_id=user.id, db=db, for_update=True)
    if onboarding is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=NEED_ONBOARDING)
    return onboarding


@router.get("", response_model=MeSchema)
async def me(current_user: CurrentUser, db: DB) -> MeSchema:
    return await build_me(current_user, db)


@router.patch("", response_model=MeSchema)
async def update_me(data: AccountUpdateSchema, current_user: CurrentUser, db: DB) -> MeSchema:
    changes = data.model_dump(exclude_unset=True)

    onboarding = None
    if "birth_date" in changes:
        onboarding = await UsersRepo.get_onboarding(user_id=current_user.id, db=db)
        if onboarding is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=NEED_ONBOARDING)

    if "username" in changes:
        if changes["username"] == current_user.username:
            del changes["username"]  
        elif await UsersRepo.existing_username(username=changes["username"], db=db):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=USERNAME_TAKEN)

    try:
        await UsersRepo.update_account(db=db, user=current_user, onboarding=onboarding, changes=changes)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=USERNAME_TAKEN)

    return await build_me(current_user, db)


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(data: ChangePasswordSchema, current_user: CurrentUser, db: DB) -> None:
    # TODO добавить ограниченное количество запросов
    if not await verify_password(data.current_password, current_user.hashed_pwd):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Неверный текущий пароль")
    if await verify_password(data.new_password, current_user.hashed_pwd):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Новый пароль совпадает с текущим"
        )
    await UsersRepo.change_password(db=db, user=current_user, hashed_pwd=await hash_password(data.new_password))


# TODO: после любого изменения интересов публиковать событие profile.interests.updated (RabbitMQ)
# TODO сделать какой то список готовых чтобы было быстрее добавлять их, также и при регистрации
@router.post("/interests", response_model=InterestsSchema, status_code=status.HTTP_201_CREATED)

async def add_interest(data: AddInterestSchema, current_user: CurrentUser, db: DB):
    onboarding = await locked_onboarding(current_user, db)
    if data.name in onboarding.interests:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Такой интерес уже есть")
    if len(onboarding.interests) >= MAX_INTERESTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Можно выбрать не больше {MAX_INTERESTS} интересов",
        )
    interests = await UsersRepo.set_interests(db, onboarding, [*onboarding.interests, data.name])
    return {"interests": interests}


@router.delete("/interests/{name}", response_model=InterestsSchema)
async def remove_interest(name: str, current_user: CurrentUser, db: DB):
    onboarding = await locked_onboarding(current_user, db)
    name = name.strip()
    if name not in onboarding.interests:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Такого интереса нет")
    interests = await UsersRepo.set_interests(
        db, onboarding, [i for i in onboarding.interests if i != name]
    )
    return {"interests": interests}


@router.delete("/interests", response_model=InterestsSchema)
async def clear_interests(current_user: CurrentUser, db: DB):
    onboarding = await locked_onboarding(current_user, db)
    return {"interests": await UsersRepo.set_interests(db, onboarding, [])}
