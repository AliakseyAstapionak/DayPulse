import os
from fastapi import Response
from typing import Literal

DEFAULT_COOKIES_AGE = 300
ACCESS_TOKEN_EXPIRE_SECONDS=3600
COOKIES_MAX_AGE = {
    'access_token': ACCESS_TOKEN_EXPIRE_SECONDS,
}

COOKIE_SECURE = os.getenv('COOKIE_SECURE', 'false').lower() in ('1', 'true', 'yes')

TokenType = Literal['access_token', 'reg_token', '2fa_token']

def set_cookies(key: TokenType, value: str, response: Response) -> None:
    response.set_cookie(
        key=key,
        value=value,
        httponly=True,
        secure=COOKIE_SECURE,   # true при работе через https (COOKIE_SECURE=true в корневом .env)
        samesite='lax',
        max_age=COOKIES_MAX_AGE.get(key, DEFAULT_COOKIES_AGE),
        path="/",
    )

async def delete_cookie(key: TokenType, response: Response) -> None:
    response.delete_cookie(key=key, path="/")
