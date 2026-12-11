
from fastapi import FastAPI

from app.api.news import router as news_router

app = FastAPI(title="news-service")

app.include_router(news_router)


@app.get("/health", tags=["service"])
async def health():
    """Проверка живости сервиса. Ничего не читает и не требует авторизации."""
    return {"status": "ok"}
