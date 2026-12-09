from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.api.login import router as login_router
from app.api.me import router as me_router
from app.api.registration import router as registration_router
from app.database import engine

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()  # аккуратно закрываем пул соединений при остановке


app = FastAPI(title="users-service", lifespan=lifespan)

app.include_router(registration_router)
app.include_router(login_router)
app.include_router(me_router)


@app.get("/health", tags=["service"])
async def health():
    return {"status": "ok"}


# ВРЕМЕННО: пока нет nginx-gateway и настоящего фронтенда, отдаём заглушку отсюда
@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})
