from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.api.login import router as login_router
from app.api.me import router as me_router
from app.api.registration import router as registration_router
from app.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()  # аккуратно закрываем пул соединений при остановке


app = FastAPI(title="users-service", lifespan=lifespan)

app.include_router(auth_router)
app.include_router(registration_router)
app.include_router(login_router)
app.include_router(me_router)


@app.get("/health", tags=["service"])
async def health():
    return {"status": "ok"}

