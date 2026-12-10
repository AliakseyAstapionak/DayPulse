import jwt

from app.config import authsettings


def decode_access_token(token: str) -> int | None:
    try:
        payload = jwt.decode(
            token,
            authsettings.JWT_SECRET,
            algorithms=[authsettings.JWT_ALGORITHM],
            options={"require": ["uid", "exp"]},
        )
        return int(payload["uid"])
    except (jwt.PyJWTError, ValueError, TypeError):
        return None
