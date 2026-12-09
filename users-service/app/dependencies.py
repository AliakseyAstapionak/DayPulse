from typing import Annotated, AsyncGenerator
from app.database import async_session

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.models.users import UsersModel
from app.repositories.users import UsersRepo
from app.tokens import decode_access_token

COOKIE_NAME = "access_token" 

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Недействительный или просроченный токен",
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session


async def get_current_user(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UsersModel:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise CREDENTIALS_EXCEPTION

    user_id = decode_access_token(token)
    if user_id is None:
        raise CREDENTIALS_EXCEPTION

    user = await UsersRepo.get_by_id(user_id=user_id, db=db)
    if user is None:
        raise CREDENTIALS_EXCEPTION

    return user