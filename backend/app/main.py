from fastapi import FastAPI

from app.api import router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="TradeForge AI API",
    version="0.1.0",
    docs_url="/docs" if settings.env != "production" else None,
    redoc_url=None,
)
app.include_router(router)


@app.get("/health/live", include_in_schema=False)
async def liveness():
    return {"status": "alive"}


@app.get("/health/ready", include_in_schema=False)
async def readiness():
    # Readiness is intentionally shallow until persistent DB/queue components land.
    return {"status": "ready", "dependencies": {"database": "not_configured"}}
