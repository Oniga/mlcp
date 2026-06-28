from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.admin_monitoring import router as admin_monitoring_router
from app.api.admin_sources import router as admin_sources_router
from app.api.admin_ui import router as admin_ui_router
from app.api.articles import router as articles_router
from app.api.auth import router as auth_router
from app.api.clicks import router as clicks_router
from app.api.collections import favorites_router, saved_router
from app.api.feedback import router as feedback_router
from app.api.meta import router as meta_router
from app.api.sources import router as sources_router
from app.api.tags import router as tags_router
from app.core.config import settings
from app.db.session import engine
from app.scheduler import start_scheduler


@asynccontextmanager
async def lifespan(_app: FastAPI):
    scheduler = await start_scheduler()
    yield
    scheduler.shutdown()


app = FastAPI(title="MLCP API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(articles_router)
app.include_router(meta_router)
app.include_router(auth_router)
app.include_router(favorites_router)
app.include_router(saved_router)
app.include_router(tags_router)
app.include_router(sources_router)
app.include_router(admin_sources_router)
app.include_router(admin_monitoring_router)
app.include_router(admin_ui_router)
app.include_router(clicks_router)
app.include_router(feedback_router)


@app.get("/health")
async def health() -> dict:
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    return {"status": "ok"}
