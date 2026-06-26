import logging
import re
import uuid
from urllib.parse import urlparse

import feedparser
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import async_session_factory, get_db
from app.models.source import Source
from app.models.user import User
from app.scraping.discovery import discover_feed_url
from app.scraping.pipeline import run_source
from app.schemas.source import AddSourceIn, MySourceOut

router = APIRouter(prefix="/sources", tags=["sources"])
logger = logging.getLogger("mlcp.sources")


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "sursa"


async def _scrape_new_source(source_id: uuid.UUID) -> None:
    # Runs after the HTTP response is sent (BackgroundTasks), with its own DB
    # session — the request's session is already closed by then. Mirrors
    # worker.py's run_source_job, just triggered immediately instead of waiting
    # for that source's next scheduled interval.
    #
    # run_source() already catches per-candidate and feed-fetch failures into
    # a ScrapeRun row, but FastAPI silently swallows ANY exception raised in a
    # background task (the response already went out, so there's nothing to
    # return it to) — this try/except is the only thing standing between a
    # truly unexpected failure (e.g. a dropped DB connection) and total
    # silence, so it's worth logging even though it should rarely fire.
    try:
        async with async_session_factory() as db:
            source = await db.get(Source, source_id)
            if source:
                await run_source(db, source)
    except Exception:
        logger.exception("Unexpected failure scraping source_id=%s in background task", source_id)


@router.get("/mine", response_model=list[MySourceOut])
async def list_my_sources(
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
) -> list[MySourceOut]:
    sources = (
        await db.scalars(select(Source).where(Source.owner_user_id == user.id).order_by(Source.name))
    ).all()
    return [
        MySourceOut(id=s.id, name=s.name, slug=s.slug, homepage_url=s.homepage_url, rss_url=s.rss_url)
        for s in sources
    ]


@router.post("", response_model=MySourceOut, status_code=201)
async def add_source(
    body: AddSourceIn,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MySourceOut:
    homepage_url = body.homepage_url.strip()
    if not homepage_url.startswith(("http://", "https://")):
        homepage_url = f"https://{homepage_url}"

    feed_url = discover_feed_url(homepage_url)
    if not feed_url:
        raise HTTPException(status_code=422, detail="Nu am găsit niciun feed RSS/Atom la acest URL.")

    parsed = feedparser.parse(feed_url)
    if parsed.bozo and not parsed.entries:
        raise HTTPException(status_code=422, detail="Feed-ul găsit nu poate fi citit.")

    hostname = urlparse(homepage_url).hostname or homepage_url
    name = parsed.feed.get("title") or hostname
    slug = _slugify(hostname)

    existing = await db.scalar(
        select(Source).where(Source.owner_user_id == user.id, Source.homepage_url == homepage_url)
    )
    if existing:
        raise HTTPException(status_code=409, detail="Ai adăugat deja această sursă.")

    source = Source(
        name=name[:120],
        slug=slug[:120],
        homepage_url=homepage_url,
        rss_url=feed_url,
        scrape_strategy="rss",
        is_enabled=True,
        owner_user_id=user.id,
    )
    db.add(source)
    await db.commit()
    background_tasks.add_task(_scrape_new_source, source.id)
    return MySourceOut(id=source.id, name=source.name, slug=source.slug, homepage_url=source.homepage_url, rss_url=source.rss_url)


@router.delete("/{source_id}", status_code=204)
async def delete_source(
    source_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
) -> None:
    source = await db.scalar(select(Source).where(Source.id == source_id, Source.owner_user_id == user.id))
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    await db.delete(source)
    await db.commit()
