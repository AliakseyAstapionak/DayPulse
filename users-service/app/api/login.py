from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.cookies import set_cookies  # проверьте путь к вашему модулю с set_cookies
from app.dependencies import get_db
from app.password import DUMMY_HASH, verify_password
from app.repositories.users import UsersRepo
from app.schemas.login import LoginResponseSchema, LoginSchema
from app.tokens import create_access_token

router = APIRouter(tags=["login"])

INVALID_CREDENTIALS = "Неверное имя пользователя или пароль"


# TODO добавить ограниченное количество запросов
@router.post("/login", response_model=LoginResponseSchema)
async def login(
    data: LoginSchema,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    user = await UsersRepo.get_by_username(username=data.username, db=db)

    hashed = user.hashed_pwd if user else DUMMY_HASH
    password_ok = await verify_password(data.password, hashed)

    if user is None or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_CREDENTIALS,
        )

    access_token = create_access_token(user.id)
    set_cookies("access_token", access_token, response)

    return {
        "is_onboarding_completed": user.is_onboarding_completed,
        "token": access_token
    }

