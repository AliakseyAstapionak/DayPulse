"""Загрузка реальных новостей из открытых RSS-лент. Ключи API не нужны, ссылки ведут на оригинальные статьи.

Как это устроено:
    * `FEEDS` задаёт список лент для каждого языка профиля;
    * `get_articles` грузит ленты параллельно, кэширует их на `FEEDS_TTL` секунд и переживает падение отдельных лент;
    * `parse_feed` превращает RSS/Atom в список `Article`, отбрасывая небезопасные ссылки;
    * `INDEX` помнит недавние новости по id, чтобы отметку можно было поставить, даже если новость уже выпала из ленты.
"""
import asyncio
import hashlib
import html
import logging
import re
import time
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse

import feedparser
import httpx

from app.config import newssettings

log = logging.getLogger("news.feeds")


@dataclass(frozen=True)
class Source:
    """Источник новостей: как показывать название пользователю и откуда брать RSS."""

    name: str
    url: str


# Ленты по языку профиля. Для остальных языков пока берём английские.
FEEDS: dict[str, list[Source]] = {
    "ru": [
        Source("Лента.ру", "https://lenta.ru/rss/news"),
        Source("РИА Новости", "https://ria.ru/export/rss2/archive/index.xml"),
        Source("Русская служба Би-би-си", "https://feeds.bbci.co.uk/russian/rss.xml"),
        Source("Хабр", "https://habr.com/ru/rss/articles/"),
        Source("N+1", "https://nplus1.ru/rss"),
        Source("Лайфхакер", "https://lifehacker.ru/feed/"),
        Source("Sports.ru", "https://www.sports.ru/rss/all_news.xml"),
    ],
    "en": [
        Source("BBC News", "https://feeds.bbci.co.uk/news/rss.xml"),
        Source("The Guardian", "https://www.theguardian.com/world/rss"),
        Source("TechCrunch", "https://techcrunch.com/feed/"),
        Source("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
        Source("BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml"),
        Source("BBC Travel", "https://feeds.bbci.co.uk/travel/rss.xml"),
    ],
}


def sources_for(locale: str | None) -> list[Source]:
    """Ленты для языка профиля: русские для `ru` (и когда язык неизвестен), английские для всех остальных языков."""
    return FEEDS["ru"] if (locale or "ru") == "ru" else FEEDS["en"]


@dataclass(frozen=True)
class Article:
    """Новость из ленты. `id` стабилен: это хеш ссылки, по нему ставятся отметки. `published` в UTC, может быть None."""

    id: str
    title: str
    source: str
    url: str
    summary: str
    published: datetime | None


TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")
MAX_PER_FEED = 60
INDEX_SIZE = 3000

# все недавно виденные новости по id: нужно, чтобы отметить новость, которая уже выпала из ленты
INDEX: "OrderedDict[str, Article]" = OrderedDict()


def clean(text: str | None, limit: int) -> str:
    """Убирает HTML-теги и лишние пробелы, раскрывает сущности (`&amp;`) и обрезает текст до `limit` символов с «…»."""
    text = SPACE_RE.sub(" ", html.unescape(TAG_RE.sub(" ", text or ""))).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def parse_feed(source: Source, content: bytes) -> list[Article]:
    """Разбирает RSS/Atom (байты ответа) в список новостей, не больше `MAX_PER_FEED` штук.

    Записи без заголовка и без ссылки `http`/`https` пропускаются: другие схемы (например, `javascript:`)
    в интерфейс попасть не должны. Описание очищается от HTML и обрезается до 280 символов.
    """
    out: list[Article] = []
    for e in feedparser.parse(content).entries[:MAX_PER_FEED]:
        url = (e.get("link") or "").strip()
        title = clean(e.get("title"), 300)
        if not title or urlparse(url).scheme not in ("http", "https") or len(url) > 1000:
            continue  # ссылки только http/https: другие схемы (javascript: и т.п.) не пропускаем
        t = e.get("published_parsed") or e.get("updated_parsed")
        published = datetime(*t[:6], tzinfo=timezone.utc) if t else None
        out.append(
            Article(
                id=hashlib.sha256(url.encode()).hexdigest()[:32],
                title=title,
                source=source.name,
                url=url,
                summary=clean(e.get("summary") or e.get("description"), 280),
                published=published,
            )
        )
    return out


# url ленты -> (когда загружена, новости)
_cache: dict[str, tuple[float, list[Article]]] = {}
# url лент, которые не удалось загрузить при последней попытке (чтобы сказать об этом пользователю)
_errors: set[str] = set()
_lock = asyncio.Lock()
RETRY_AFTER = 60  # после неудачной загрузки пробуем снова через минуту


async def _load(client: httpx.AsyncClient, source: Source) -> list[Article]:
    """Скачивает одну ленту и разбирает её; при HTTP-ошибке бросает исключение."""
    r = await client.get(source.url)
    r.raise_for_status()
    return parse_feed(source, r.content)


def _is_stale(source: Source, now: float) -> bool:
    """Лента ещё не загружалась или её кэш старше `FEEDS_TTL`."""
    item = _cache.get(source.url)
    return item is None or now - item[0] > newssettings.FEEDS_TTL


async def get_articles(sources: list[Source]) -> list[Article]:
    """Новости из лент `sources`: устаревшие загружает параллельно, упавшие пропускает (оставляя старые данные), остальные берёт из кэша."""
    if any(_is_stale(s, time.monotonic()) for s in sources):
        async with _lock:  # одновременные запросы не должны грузить одни и те же ленты по нескольку раз
            now = time.monotonic()
            stale = [s for s in sources if _is_stale(s, now)]
            if stale:
                headers = {"User-Agent": "DayPulse-news/1.0 (+rss reader)"}
                async with httpx.AsyncClient(
                    timeout=newssettings.FETCH_TIMEOUT, follow_redirects=True, headers=headers
                ) as client:
                    results = await asyncio.gather(*(_load(client, s) for s in stale), return_exceptions=True)
                for s, res in zip(stale, results):
                    if isinstance(res, Exception):
                        log.warning("лента %s недоступна: %s", s.name, res)
                        _errors.add(s.url)
                        old = _cache.get(s.url, (0, []))[1]  # оставляем старые новости, если они были
                        _cache[s.url] = (now - newssettings.FEEDS_TTL + RETRY_AFTER, old)
                    else:
                        _cache[s.url] = (now, res)
                        _errors.discard(s.url)
                        for a in res:
                            INDEX[a.id] = a
                            INDEX.move_to_end(a.id)
                while len(INDEX) > INDEX_SIZE:
                    INDEX.popitem(last=False)
    return [a for s in sources for a in _cache.get(s.url, (0, []))[1]]


def unavailable(sources: list[Source]) -> list[str]:
    """Названия лент из `sources`, которые не удалось загрузить при последней попытке."""
    return [s.name for s in sources if s.url in _errors]
