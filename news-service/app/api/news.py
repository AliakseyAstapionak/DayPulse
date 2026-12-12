from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from app.dependencies import DB, CurrentProfile, UserId
from app.repositories.feedback import FeedbackRepo
from app.schemas.news import NewsItemSchema, NewsOutSchema, TasteSchema, VoteInSchema, VoteOutSchema
from app.services import feeds
from app.services.ranking import Taste, UserTopics, build_taste, rank, topic_hits

router = APIRouter(prefix="/news", tags=["news"])

ArticleId = Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")]


def taste_schema(t: Taste) -> TasteSchema:
    """Превращает внутренние веса вкусов в короткие списки тем для ответа API."""
    return TasteSchema(more=t.more, less=t.less)


@router.get("/", response_model=NewsOutSchema)
async def get_news(user_id: UserId, profile: CurrentProfile, db: DB, limit: int = Query(default=8, ge=1, le=100)):
    """Подборка новостей с причинами показа; запрашиваем `limit + 1` штук, чтобы понять, есть ли продолжение (`has_more`)."""
    sources = feeds.sources_for(profile.locale if profile else None)
    articles = await feeds.get_articles(sources)
    taste = build_taste(await FeedbackRepo.list_for_user(user_id, db))
    ranked = rank(articles, profile, taste, limit + 1)  # лишняя новость нужна только чтобы понять, есть ли продолжение
    has_more = len(ranked) > limit
    ranked = ranked[:limit]
    return NewsOutSchema(
        items=[
            NewsItemSchema(
                id=r.article.id, title=r.article.title, source=r.article.source, url=r.article.url,
                published=r.article.published, summary=r.article.summary, reasons=r.reasons,
                vote=taste.votes.get(r.article.id),
            )
            for r in ranked
        ],
        personalized=profile is not None,
        has_more=has_more,
        taste=taste_schema(taste),
        unavailable_sources=feeds.unavailable(sources),
        sources_total=len(sources),
    )


@router.put("/{article_id}/vote", response_model=VoteOutSchema)
async def set_vote(article_id: ArticleId, data: VoteInSchema, user_id: UserId, profile: CurrentProfile, db: DB):
    """Ставит новости отметку 1 или -1, запоминает её темы и возвращает обновлённые вкусы."""
    article = feeds.INDEX.get(article_id)
    if article is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Новость уже недоступна, обновите подборку")
    topics = sorted(topic_hits(article, UserTopics.from_profile(profile)))  # темы запоминаем в момент отметки
    await FeedbackRepo.set_vote(
        user_id,
        dict(article_id=article.id, title=article.title[:300], source=article.source[:80], url=article.url, topics=topics),
        data.vote,
        db,
    )
    taste = build_taste(await FeedbackRepo.list_for_user(user_id, db))
    return VoteOutSchema(article_id=article.id, vote=data.vote, taste=taste_schema(taste))


@router.delete("/feedback", status_code=status.HTTP_204_NO_CONTENT)
async def reset_feedback(user_id: UserId, db: DB) -> Response:
    """Удаляет все отметки пользователя: сбрасывает адаптацию подборки."""
    await FeedbackRepo.clear(user_id, db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/{article_id}/vote", status_code=status.HTTP_204_NO_CONTENT)
async def remove_vote(article_id: ArticleId, user_id: UserId, db: DB) -> Response:
    """Снимает отметку с одной новости."""
    await FeedbackRepo.remove_vote(user_id, article_id, db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
