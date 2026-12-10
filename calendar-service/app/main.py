from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.events import router as events_router
from app.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose() \

app = FastAPI(title="calendar-service", lifespan=lifespan)

app.include_router(events_router)


@app.get("/health", tags=["service"])
async def health():
    return {"status": "ok"}
