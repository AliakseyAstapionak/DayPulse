"""Клиент users-service: читает интересы, цель и язык пользователя для подбора новостей."""
import logging
from dataclasses import dataclass

import httpx

from app.config import newssettings

log = logging.getLogger("news.profile")


@dataclass(frozen=True)
class Profile:

    interests: tuple[str, ...]
    goal: str | None
    locale: str


async def fetch_profile(cookie: str | None) -> Profile | None:

    if not cookie:
        return None
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.get(f"{newssettings.USERS_URL}/me", headers={"Cookie": cookie})
        if r.status_code != 200:
            log.warning("users-service /me ответил %s", r.status_code)
            return None
        p = r.json().get("profile")
    except (httpx.HTTPError, ValueError) as e:
        log.warning("не удалось получить профиль: %s", e)
        return None
    if not p or not p.get("interests"):
        return None
    return Profile(interests=tuple(p["interests"]), goal=p.get("goal"), locale=p.get("locale") or "ru")
