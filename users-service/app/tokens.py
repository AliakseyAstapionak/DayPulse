from datetime import datetime, timedelta, timezone

import jwt

from app.config import authsettings


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "uid": str(user_id),
        "exp": now + timedelta(minutes=authsettings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, authsettings.JWT_SECRET, algorithm=authsettings.JWT_ALGORITHM)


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
