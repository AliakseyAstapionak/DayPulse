from typing import Annotated, AsyncGenerator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Не авторизован",
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session


async def get_current_user_id(x_user_id: Annotated[str | None, Header()] = None) -> int:
    """JWT проверяет nginx (auth_request -> users-service), сюда id приходит в заголовке X-User-Id.

    Сервис нельзя открывать наружу в обход nginx: иначе этот заголовок можно подделать.
    """
    if x_user_id is None or not x_user_id.isdecimal():
        raise CREDENTIALS_EXCEPTION
    return int(x_user_id)


UserId = Annotated[int, Depends(get_current_user_id)]
DB = Annotated[AsyncSession, Depends(get_db)]
