"""Зависимости FastAPI: сессия БД, id пользователя от nginx и профиль из users-service."""
from typing import Annotated, AsyncGenerator

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.services.profile import Profile, fetch_profile


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session


async def get_current_user_id(x_user_id: Annotated[str | None, Header()] = None) -> int:
    # X-User-Id выставляет nginx после проверки JWT (auth_request), клиентский заголовок он подменяет
    if x_user_id is None or not x_user_id.isdecimal():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Не авторизован")
    return int(x_user_id)


async def get_profile(request: Request, _: Annotated[int, Depends(get_current_user_id)]) -> Profile | None:
    return await fetch_profile(request.headers.get("cookie"))


UserId = Annotated[int, Depends(get_current_user_id)]
DB = Annotated[AsyncSession, Depends(get_db)]
CurrentProfile = Annotated[Profile | None, Depends(get_profile)]
