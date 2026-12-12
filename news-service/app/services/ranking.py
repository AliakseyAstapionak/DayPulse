"""Подбор новостей: интересы и цель из профиля + отметки пользователя. К каждой новости собираем причины показа.

Оценка новости складывается из:
    * совпадений с интересами пользователя (до 4 баллов за тему, заголовок весит больше описания);
    * совпадений с целью из профиля;
    * веса тем и источников, накопленного по отметкам «интересно» / «не интересно»;
    * небольшой добавки за свежесть (нужна, чтобы свежие новости опережали старые при равных баллах).

Новости делятся на «подходящие» (есть повод показать именно этому человеку) и «общие» (просто свежие).
Из них список набирается в фиксированном порядке, поэтому на большем `limit` он начинается с тех же новостей,
и «Показать ещё» не перемешивает уже показанное. Подробнее: `rank`.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from app.config import newssettings
from app.models.feedback import NewsFeedbackModel
from app.services.feeds import Article
from app.services.profile import Profile
from app.services.topics import (
    CATALOG_KEYS, Matcher, catalog_hits, hit_for, norm, stem, words,
)

INTEREST_WEIGHT = 1.0  # вклад совпадения с интересом (до 4 баллов за тему)
GOAL_WEIGHT = 1.5  # за каждое слово цели, найденное в новости (не больше двух слов)
VOTE_TOPIC_WEIGHT = 1.2  # на сколько одна «чистая» отметка по теме сдвигает оценку
VOTE_SOURCE_WEIGHT = 0.4  # вес отметок по источнику слабее, чем по теме
FRESH_WEIGHT = 0.6  # максимум добавки за свежесть; за MAX_AGE_DAYS падает до нуля
VOTE_CLAMP = 3.0  # ограничиваем накопленный вес, чтобы одна тема не заглушила всё
HALF_LIFE_DAYS = 30.0  # старые отметки постепенно теряют силу
PER_SOURCE_LIMIT = 4  # сколько новостей из одного источника берём в первую очередь, чтобы лента была разнообразной
BLOCK_AT = -2.0  # темы с таким весом и ниже в общую ленту не попадают


@dataclass
class Taste:
    """Вкусы пользователя, выученные по отметкам.

    topics: тема -> вес (положительный: «интересно», отрицательный: «не интересно»), от -3 до 3.
    sources: источник -> вес (так же).
    votes: id новости -> 1 / -1, нужен, чтобы скрывать «не интересно» и подсвечивать «интересно».
    """

    topics: dict[str, float] = field(default_factory=dict)
    sources: dict[str, float] = field(default_factory=dict)
    votes: dict[str, int] = field(default_factory=dict)  # article_id -> 1 / -1

    @property
    def more(self) -> list[str]:
        """До трёх тем с заметным плюсом (вес от 0,8): их показываем чаще."""
        return [t for t, w in sorted(self.topics.items(), key=lambda x: -x[1]) if w >= 0.8][:3]

    @property
    def less(self) -> list[str]:
        """До трёх тем с заметным минусом (вес от -0,8): их показываем реже."""
        return [t for t, w in sorted(self.topics.items(), key=lambda x: x[1]) if w <= -0.8][:3]


def build_taste(rows: list[NewsFeedbackModel], now: datetime | None = None) -> Taste:
    """Считает вкусы по отметкам: вес отметки вдвое падает за `HALF_LIFE_DAYS`, суммы по темам и источникам ограничены `VOTE_CLAMP`."""

    now = now or datetime.now(timezone.utc)
    taste = Taste()
    for r in rows:
        taste.votes[r.article_id] = r.vote
        ts = r.updated_at if r.updated_at.tzinfo else r.updated_at.replace(tzinfo=timezone.utc)
        w = r.vote * 0.5 ** (max(0.0, (now - ts).total_seconds()) / 86400 / HALF_LIFE_DAYS)
        for t in r.topics or []:
            taste.topics[t] = taste.topics.get(t, 0.0) + w
        taste.sources[r.source] = taste.sources.get(r.source, 0.0) + w
    clamp = lambda d: {k: max(-VOTE_CLAMP, min(VOTE_CLAMP, v)) for k, v in d.items()}
    taste.topics, taste.sources = clamp(taste.topics), clamp(taste.sources)
    return taste


@dataclass
class UserTopics:
    """Темы пользователя: ключ темы -> (название для показа, шаблон поиска слов)."""
    items: dict[str, tuple[str, Matcher]]

    @staticmethod
    def from_profile(profile: Profile | None) -> "UserTopics":
        """Строит темы из интересов: известные берёт из каталога, свои превращает в поиск по основам слов."""

        items: dict[str, tuple[str, Matcher]] = {}
        for raw in (profile.interests if profile else ()):
            raw = raw.strip()
            std = CATALOG_KEYS.get(norm(raw))
            if std:
                items[std] = (std, Matcher.build(()))  # matcher не нужен: берём из каталога
            elif raw:
                stems = [stem(w) for w in words(raw) if len(w) >= 3]
                if stems:
                    items[raw.lower()] = (raw, Matcher.build(stems))
        return UserTopics(items)


def topic_hits(article: Article, ut: UserTopics) -> dict:
    """Темы, найденные в новости: темы каталога и собственные интересы пользователя."""
    hits = dict(catalog_hits(article))
    for tid, (_, m) in ut.items.items():
        if tid not in CATALOG_KEYS.values():
            h = hit_for(article, m)
            if h:
                hits[tid] = h
    return hits


def goal_hit(article: Article, goal_matcher: Matcher | None) -> list[str]:
    """Слова из цели пользователя, найденные в новости (для показа не больше двух)."""
    if not goal_matcher:
        return []
    h = hit_for(article, goal_matcher)
    return h.shown if h else []


def quote(ws: list[str]) -> str:
    """Оформляет слова в «ёлочках» через запятую для текста причины."""
    return ", ".join(f"«{w}»" for w in ws)


@dataclass
class Ranked:

    article: Article
    reasons: list[str]
    topics: list[str]
    score: float


def rank(
    articles: list[Article], profile: Profile | None, taste: Taste, limit: int, now: datetime | None = None
) -> list[Ranked]:

    now = now or datetime.now(timezone.utc)
    oldest = now - timedelta(days=newssettings.MAX_AGE_DAYS)
    ut = UserTopics.from_profile(profile)
    goal_stems = [stem(w) for w in words(profile.goal or "") if len(w) >= 5] if profile else []
    goal_m = Matcher.build(goal_stems) if goal_stems else None
    blocked = {t for t, w in taste.topics.items() if w <= BLOCK_AT}

    personal: list[Ranked] = []
    general: list[Ranked] = []
    seen_titles: set[str] = set()
    for a in articles:
        if taste.votes.get(a.id) == -1 or (a.published and a.published < oldest):
            continue
        key = norm(a.title)
        if key in seen_titles:  # одна новость из нескольких лент
            continue
        seen_titles.add(key)

        hits = topic_hits(a, ut)
        age_h = (now - a.published).total_seconds() / 3600 if a.published else 48
        fresh = FRESH_WEIGHT * max(0.0, 1 - age_h / (24 * newssettings.MAX_AGE_DAYS))
        relevance, reasons = 0.0, []

        for tid, (display, _) in ut.items.items():
            h = hits.get(tid)
            if h:
                relevance += INTEREST_WEIGHT * h.score
                reasons.append(f"Тема «{display}» из ваших интересов: в новости есть {quote(h.shown)}")
        gh = goal_hit(a, goal_m)
        if gh:
            relevance += GOAL_WEIGHT * min(2, len(gh))
            reasons.append(f"Связано с вашей целью «{profile.goal}»: {quote(gh)}")

        liked_topics = []
        for tid in hits:
            w = taste.topics.get(tid, 0.0)
            if w > 0:
                relevance += VOTE_TOPIC_WEIGHT * w
                if w >= 0.5:
                    liked_topics.append(tid)
            elif w < 0:
                relevance += VOTE_TOPIC_WEIGHT * w
        if liked_topics:
            reasons.append(f"Вы отмечали «интересно» у новостей по теме {quote(liked_topics[:2])}")
        sw = taste.sources.get(a.source, 0.0)
        if sw:
            relevance += VOTE_SOURCE_WEIGHT * sw
            if sw >= 1:
                reasons.append(f"Вам нравились новости из источника «{a.source}»")

        topics = sorted(hits)
        has_signal = bool(gh) or any(t in hits for t in ut.items) or bool(liked_topics)
        if has_signal and relevance > 0:
            personal.append(Ranked(a, reasons[:3], topics, relevance + fresh))
        elif not (blocked & set(hits)) and relevance >= 0:
            why = "Свежая новость из общей ленты: совпадений с вашими интересами не нашлось"
            if profile is None:
                why = "Свежая новость из общей ленты: профиль с интересами пока недоступен"
            general.append(Ranked(a, [why], topics, fresh))

    out: list[Ranked] = []
    used: set[str] = set()
    counts: dict[str, int] = {}

    def pick(pool: list[Ranked], cap: int | None) -> None:
        for r in sorted(pool, key=lambda r: -r.score):
            if len(out) >= limit:
                return
            src = r.article.source
            if r.article.id in used or (cap is not None and counts.get(src, 0) >= cap):
                continue
            out.append(r)
            used.add(r.article.id)
            counts[src] = counts.get(src, 0) + 1

    # Порядок шагов фиксирован, поэтому список на limit=16 начинается ровно с того же, что и на limit=8:
    # кнопка «Показать ещё» только дописывает новости в конец, а уже показанные не перемешиваются.
    pick(personal, PER_SOURCE_LIMIT)  # сначала подходящие, не больше 4 из одного источника, чтобы лента была разнообразной
    pick(general, PER_SOURCE_LIMIT)  # затем общая лента, тоже не больше 4 из одного источника
    pick(personal, None)  # когда строгий список кончился, лимит источника снимаем и листать можно дальше:
    pick(general, None)  # сначала оставшиеся подходящие, потом оставшиеся общие
    return out
