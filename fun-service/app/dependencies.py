from typing import Annotated

from fastapi import Depends, Header, HTTPException, status


async def get_current_user_id(x_user_id: Annotated[str | None, Header()] = None) -> int:
    # X-User-Id выставляет nginx после проверки JWT (auth_request), клиентский заголовок он подменяет
    if x_user_id is None or not x_user_id.isdecimal():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Не авторизован")
    return int(x_user_id)


UserId = Annotated[int, Depends(get_current_user_id)]
