import uuid
from urllib.parse import urlparse

import feedparser
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.api.sources import _scrape_new_source, _slugify
from app.db.session import get_db
from app.models.source import Source
from app.models.user import User
from app.scraping.discovery import discover_feed_url
from app.schemas.admin import AdminSourceCreateIn, AdminSourceOut, AdminSourceUpdateIn

router = APIRouter(prefix="/admin/sources", tags=["admin"])


def _out(source: Source) -> AdminSourceOut:
    return AdminSourceOut(
        id=source.id,
        name=source.name,
        slug=source.slug,
        homepage_url=source.homepage_url,
        rss_url=source.rss_url,
        category_default=source.category_default,
        logo_url=source.logo_url,
        is_enabled=source.is_enabled,
        fetch_interval_minutes=source.fetch_interval_minutes,
    )


async def _get_global_source(db: AsyncSession, source_id: uuid.UUID) -> Source:
    source = await db.get(Source, source_id)
    if not source or source.owner_user_id is not None:
        raise HTTPException(status_code=404, detail="Source not found")
    return source


@router.get("", response_model=list[AdminSourceOut])
async def list_sources(
    db: AsyncSession = Depends(get_db), _admin: User = Depends(get_current_admin_user)
) -> list[AdminSourceOut]:
    sources = (
        await db.scalars(select(Source).where(Source.owner_user_id.is_(None)).order_by(Source.name))
    ).all()
    return [_out(s) for s in sources]


async def _create_global_source(db: AsyncSession, body: AdminSourceCreateIn) -> Source:
    """Shared by the JSON admin API and the server-rendered admin-ui form."""
    homepage_url = body.homepage_url.strip()
    if not homepage_url.startswith(("http://", "https://")):
        homepage_url = f"https://{homepage_url}"

    feed_url = body.rss_url or discover_feed_url(homepage_url)
    if not feed_url:
        raise HTTPException(status_code=422, detail="Nu am găsit niciun feed RSS/Atom la acest URL.")

    parsed = feedparser.parse(feed_url)
    if parsed.bozo and not parsed.entries:
        raise HTTPException(status_code=422, detail="Feed-ul găsit nu poate fi citit.")

    hostname = urlparse(homepage_url).hostname or homepage_url
    name = (body.name or parsed.feed.get("title") or hostname)[:120]
    slug = _slugify(hostname)[:120]

    existing = await db.scalar(
        select(Source).where(Source.owner_user_id.is_(None), Source.slug == slug)
    )
    if existing:
        raise HTTPException(status_code=409, detail="Există deja o sursă globală cu acest slug.")

    source = Source(
        name=name,
        slug=slug,
        homepage_url=homepage_url,
        rss_url=feed_url,
        scrape_strategy="rss",
        is_enabled=True,
        fetch_interval_minutes=body.fetch_interval_minutes,
        category_default=body.category_default,
        logo_url=body.logo_url,
        owner_user_id=None,
    )
    db.add(source)
    await db.commit()
    return source


async def _update_global_source(db: AsyncSession, source: Source, body: AdminSourceUpdateIn) -> Source:
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(source, field, value)
    await db.commit()
    return source


@router.post("", response_model=AdminSourceOut, status_code=201)
async def create_source(
    body: AdminSourceCreateIn,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin_user),
) -> AdminSourceOut:
    source = await _create_global_source(db, body)
    background_tasks.add_task(_scrape_new_source, source.id)
    return _out(source)


@router.patch("/{source_id}", response_model=AdminSourceOut)
async def update_source(
    source_id: uuid.UUID,
    body: AdminSourceUpdateIn,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin_user),
) -> AdminSourceOut:
    source = await _get_global_source(db, source_id)
    source = await _update_global_source(db, source, body)
    return _out(source)


@router.delete("/{source_id}", status_code=204)
async def delete_source(
    source_id: uuid.UUID, db: AsyncSession = Depends(get_db), _admin: User = Depends(get_current_admin_user)
) -> None:
    source = await _get_global_source(db, source_id)
    await db.delete(source)
    await db.commit()
