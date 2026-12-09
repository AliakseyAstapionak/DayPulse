from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.users import UsersModel
from app.password import hash_password
from app.repositories.users import UsersRepo
from app.schemas.registration import (
    OnboardRequestSchema,
    OnboardingResponseSchema,
    RegistrationSchema,
    UserOutSchema,
)

router = APIRouter(prefix="/registration", tags=["registration"])

USERNAME_TAKEN = "Пользователь с таким именем уже существует!"


# TODO добавить ограниченное количество запросов
@router.post("", response_model=UserOutSchema, status_code=status.HTTP_201_CREATED)
async def registration(
    newuser: RegistrationSchema,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UsersModel:
    if await UsersRepo.existing_username(username=newuser.username, db=db):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=USERNAME_TAKEN)

    hashed_pwd = await hash_password(newuser.password)

    try:
        return await UsersRepo.create(
            username=newuser.username,
            hashed_pwd=hashed_pwd,
            db=db,
        )
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=USERNAME_TAKEN)


# TODO если 409 перенаправить на изменение
@router.post(
    "/onboard",
    response_model=OnboardingResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
async def onboard_registration(
    data: OnboardRequestSchema,
    current_user: Annotated[UsersModel, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OnboardingResponseSchema:
    if current_user.is_onboarding_completed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Онбординг уже пройден",
        )

    try:
        onboarding = await UsersRepo.complete_onboarding(
            db=db,
            user=current_user,
            birth_date=data.birth_date,
            interests=data.interests,
            timezone=data.timezone,
            locale=data.locale,
            goal=data.goal,
        )
    except IntegrityError:
        # два запроса одновременно: UNIQUE(user_id) не даст создать второй профиль
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Онбординг уже пройден",
        )

    return OnboardingResponseSchema.model_validate(onboarding)