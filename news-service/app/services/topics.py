
import re
from dataclasses import dataclass
from functools import lru_cache

from app.services.feeds import Article


CATALOG: dict[str, tuple[str, ...]] = {
    "Музыка": ("музык", "концерт", "альбом", "певец", "певиц", "песн", "гитар", "рэпер", "джаз", "оркестр", "композитор", "music", "album", "concert", "singer", "band", "song"),
    "Спорт": ("спорт", "футбол", "хоккей", "теннис", "баскетбол", "матч", "чемпионат", "олимпи", "турнир", "тренер", "биатлон", "волейбол", "футболист", "football", "soccer", "tennis", "olympic", "championship", "league", "match"),
    "Путешествия": ("путешеств", "туризм", "турист", "авиарейс", "авиакомпан", "аэропорт", "отел", "курорт", "виза", "маршрут", "travel", "tourism", "tourist", "flight", "airline", "airport", "hotel", "resort", "destination"),
    "Книги": ("книг", "роман", "писател", "литератур", "издательств", "автор", "поэт", "бестселлер", "book", "novel", "author", "writer", "literature", "bestseller"),
    "Кино": ("кино", "фильм", "сериал", "режиссер", "актер", "актриса", "премьер", "кинотеатр", "оскар", "movie", "film", "cinema", "director", "actor", "actress", "netflix", "oscar"),
    "Кулинария": ("кулинар", "рецепт", "блюд", "ресторан", "повар", "шеф-повар", "выпечк", "кухн", "еда", "food", "recipe", "chef", "restaurant", "cooking", "cuisine"),
    "Технологии": ("технолог", "гаджет", "смартфон", "процессор", "нейросет", "искусственн", "робот", "программ", "приложени", "iphone", "android", "стартап", "кибер", "tech", "software", "startup", "smartphone", "chip", "robot", "cyber", "gadget"),
    "Искусство": ("искусств", "выставк", "музей", "художник", "картин", "галере", "скульптур", "театр", "балет", "art", "museum", "gallery", "painting", "exhibition", "theatre", "theater", "ballet"),
    "Природа": ("природ", "климат", "заповедник", "животн", "экологи", "лес", "океан", "вулкан", "погод", "nature", "climate", "wildlife", "ecolog", "forest", "ocean", "volcano", "weather", "species"),
    "Йога": ("йог", "медитаци", "осознанн", "здоров", "wellness", "yoga", "meditation", "mindful", "fitness", "тренировк", "зож"),
    "Игры": ("игр", "геймер", "видеоигр", "playstation", "xbox", "nintendo", "steam", "киберспорт", "game", "gaming", "esports", "gamer"),
    "Фотография": ("фотограф", "фотоаппарат", "камер", "объектив", "снимок", "фотосессия", "photo", "camera", "lens", "photographer"),
}

WORD_RE = re.compile(r"[a-zа-я0-9]+(?:-[a-zа-я0-9]+)*")


def norm(text: str) -> str:
    """Приводит текст к нижнему регистру и заменяет «ё» на «е»."""
    return text.lower().replace("ё", "е")


def words(text: str) -> list[str]:
    """Разбивает текст на слова (латиница, кириллица, цифры, дефис)."""
    return WORD_RE.findall(norm(text))


def stem(word: str) -> str:
    """Грубая основа слова: отбрасывает 2–3 последние буквы, чтобы находить разные формы слова."""

    if len(word) <= 4:
        return word
    return word[:-2] if len(word) <= 7 else word[:-3]


@dataclass(frozen=True)
class Matcher:
    """Поиск слов по основам: длинные основы ищем по началу слова, короткие только целиком."""

    prefixes: tuple[str, ...]  # основы длиннее 3 букв
    exact: frozenset[str]  # короткие слова: только целиком

    @staticmethod
    def build(stems: list[str] | tuple[str, ...]) -> "Matcher":
        """Собирает поисковик из списка основ."""
        s = {norm(x) for x in stems if x}
        return Matcher(tuple(sorted(x for x in s if len(x) >= 4)), frozenset(x for x in s if len(x) < 4))

    def find(self, tokens: frozenset[str] | set[str]) -> list[str]:
        """Слова из `tokens`, подходящие под основы."""
        return sorted(t for t in tokens if t in self.exact or (self.prefixes and t.startswith(self.prefixes)))


CATALOG_MATCHERS = {name: Matcher.build(st) for name, st in CATALOG.items()}
CATALOG_KEYS = {norm(name): name for name in CATALOG}


@dataclass(frozen=True)
class Hit:
    """Совпадения темы в новости: слова в заголовке и в описании."""

    title: tuple[str, ...]  # слова-совпадения в заголовке
    text: tuple[str, ...]  # слова-совпадения в описании

    @property
    def score(self) -> float:
        """Оценка совпадения, максимум 4 балла: слово в заголовке весит вдвое больше слова в описании."""
        return float(min(4, 2 * len(self.title) + len(self.text)))

    @property
    def shown(self) -> list[str]:
        """До двух слов-совпадений для текста причины."""
        return list(dict.fromkeys(self.title + self.text))[:2]


def tokens(article: Article) -> tuple[frozenset[str], frozenset[str]]:
    """Слова заголовка и слова описания новости."""
    return frozenset(words(article.title)), frozenset(words(article.summary))


def hit_for(article: Article, matcher: Matcher) -> Hit | None:
    """Совпадения поисковика в новости или `None`."""
    t, s = tokens(article)
    h = Hit(tuple(matcher.find(t)), tuple(w for w in matcher.find(s) if w not in t))
    return h if (h.title or h.text) else None


@lru_cache(maxsize=4096)
def catalog_hits(article: Article) -> dict[str, Hit]:
    """Совпадения новости со всеми темами каталога (результат кэшируется)."""
    out = {}
    for name, m in CATALOG_MATCHERS.items():
        h = hit_for(article, m)
        if h:
            out[name] = h
    return out
