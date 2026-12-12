from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.fun import router as fun_router
from app.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="fun-service", lifespan=lifespan)

app.include_router(fun_router)


@app.get("/health", tags=["service"])
async def health():
    return {"status": "ok"}
