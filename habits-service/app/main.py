from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.habits import router as habits_router
from app.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    
    yield
    await engine.dispose()  


app = FastAPI(title="habits-service", lifespan=lifespan)

app.include_router(habits_router)


@app.get("/health", tags=["service"])
async def health():
    return {"status": "ok"}
