from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.cookies import delete_cookie, set_cookies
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

    # всегда проверяем хеш чтобы не светить тайминг
    hashed = user.hashed_pwd if user else DUMMY_HASH
    password_ok = await verify_password(data.password, hashed)

    if user is None or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_CREDENTIALS,
        )

    set_cookies("access_token", create_access_token(user.id), response)
    return {"is_onboarding_completed": user.is_onboarding_completed}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    await delete_cookie("access_token", response)
