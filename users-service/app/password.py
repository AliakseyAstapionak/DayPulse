import asyncio

import bcrypt


def _hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify(password: str, hashed: str) -> bool:
    raw = password.encode("utf-8")
    if len(raw) > 72:  # bcrypt принимает максимум 72 байта; такой пароль точно не наш
        return False
    return bcrypt.checkpw(raw, hashed.encode("utf-8"))


DUMMY_HASH = _hash("dummy-password-for-timing-wrer-rwf4-fHe3-fnss")


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_hash, password)


async def verify_password(password: str, hashed: str) -> bool:
    return await asyncio.to_thread(_verify, password, hashed)
