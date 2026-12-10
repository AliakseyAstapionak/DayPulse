from fastapi import FastAPI

from app.api.fun import router as fun_router

app = FastAPI(title="fun-service")

app.include_router(fun_router)


@app.get("/health", tags=["service"])
async def health():
    return {"status": "ok"}
