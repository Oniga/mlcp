import logging
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from app.db.session import async_session_factory
from app.models.source import Source
from app.scraping.pipeline import run_source
from app.scraping.retention import archive_old_articles

logger = logging.getLogger("mlcp.scheduler")


async def run_source_job(source_id) -> None:
    async with async_session_factory() as db:
        source = await db.get(Source, source_id)
        if not source or not source.is_enabled:
            return
        run = await run_source(db, source)
        logger.info(
            "source=%s status=%s found=%s new=%s failed=%s",
            source.slug,
            run.status,
            run.items_found,
            run.items_new,
            run.items_failed,
        )


async def run_retention_job() -> None:
    async with async_session_factory() as db:
        archived = await archive_old_articles(db)
        logger.info("retention archived=%s", archived)


async def start_scheduler() -> AsyncIOScheduler:
    # Runs in-process inside the API, not as a separate worker: Render's free
    # plan has no background-worker service type, and this matches the
    # original "APScheduler in-process is enough at this scale" design anyway.
    # Don't run the API with multiple Uvicorn workers without revisiting this
    # — every worker process would schedule (and run) the same jobs.
    scheduler = AsyncIOScheduler()

    async with async_session_factory() as db:
        sources = (await db.scalars(select(Source).where(Source.is_enabled.is_(True)))).all()

    for source in sources:
        scheduler.add_job(
            run_source_job,
            trigger="interval",
            minutes=source.fetch_interval_minutes,
            args=[source.id],
            # source.id, not source.slug: slugs are only unique among global
            # sources — two different users' private sources can collide
            # (e.g. both adding the same homepage), which previously crashed
            # the scheduler with a ConflictingIdError at startup.
            id=f"source-{source.id}",
            jitter=30,
            # Interval triggers otherwise wait a full interval before the
            # first run — fire immediately on startup too, so a fresh deploy
            # (or a free-tier Render instance waking from sleep) doesn't sit
            # with an empty feed for up to fetch_interval_minutes.
            next_run_time=datetime.now(),
        )

    scheduler.add_job(run_retention_job, trigger="interval", hours=24, id="retention")

    scheduler.start()
    logger.info("scheduler started with %s source jobs", len(sources))
    return scheduler
