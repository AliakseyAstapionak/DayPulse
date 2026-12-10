from fastapi import APIRouter, HTTPException, Request, Response, status

from app.dependencies import COOKIE_NAME, CREDENTIALS_EXCEPTION
from app.tokens import decode_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/verify", status_code=status.HTTP_204_NO_CONTENT, include_in_schema=False)
async def verify(request: Request, response: Response) -> None:
    """Для nginx auth_request: проверяет куку access_token и отдаёт id в заголовке X-User-Id.

    Другие сервисы токен не проверяют, они доверяют X-User-Id от nginx.
    Наружу этот путь закрыт в nginx.conf.
    """
    token = request.cookies.get(COOKIE_NAME)
    user_id = decode_access_token(token) if token else None
    if user_id is None:
        raise CREDENTIALS_EXCEPTION
    response.headers["X-User-Id"] = str(user_id)
