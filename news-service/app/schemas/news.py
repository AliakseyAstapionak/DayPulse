"""Схемы запросов и ответов API новостей."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class NewsItemSchema(BaseModel):
    """Новость в подборке: заголовок, источник, ссылка и причины показа."""

    id: str
    title: str
    source: str
    url: str
    published: datetime | None
    summary: str
    reasons: list[str]  # почему новость попала в подборку
    vote: Literal[1, -1] | None = None


class TasteSchema(BaseModel):
    """Темы, которых по отметкам показываем больше и меньше."""

    more: list[str]  # темы, которых показываем больше
    less: list[str]  # темы, которых показываем меньше


class NewsOutSchema(BaseModel):

    items: list[NewsItemSchema]
    personalized: bool  # False: профиль недоступен, лента общая
    has_more: bool  # есть ли ещё новости после этих (для кнопки «Показать ещё»)
    taste: TasteSchema
    unavailable_sources: list[str] = []  # ленты, которые не загрузились (остальные работают)
    sources_total: int = 0  # сколько лент опрашивается для этого пользователя


class VoteInSchema(BaseModel):

    vote: Literal[1, -1]


class VoteOutSchema(BaseModel):

    article_id: str
    vote: Literal[1, -1]
    taste: TasteSchema
