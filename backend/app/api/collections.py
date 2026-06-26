"""Favorites and Saved are structurally identical (a user<->article join table
with list/status/add/remove semantics) so both routers are built from one
factory instead of duplicating the same five queries twice."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.article import Article
from app.models.favorite import Favorite
from app.models.saved_article import SavedArticle
from app.models.source import Source
from app.models.user import User
from app.schemas.article import ArticleCardOut
from app.schemas.collections import CollectionStatusOut


def _build_collection_router(model: type[Favorite] | type[SavedArticle], prefix: str, tag: str) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.get("", response_model=list[ArticleCardOut])
    async def list_items(
        db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
    ) -> list[ArticleCardOut]:
        stmt = (
            select(Article, Source.name, Source.slug)
            .join(model, model.article_id == Article.id)
            .join(Source, Source.id == Article.source_id)
            .where(model.user_id == user.id)
            .order_by(model.created_at.desc())
        )
        rows = (await db.execute(stmt)).all()
        return [
            ArticleCardOut(
                id=article.id,
                title=article.title,
                summary=article.summary,
                thumbnail_url=article.thumbnail_url,
                author=article.author,
                category=article.category,
                published_at=article.published_at,
                source_name=source_name,
                source_slug=source_slug,
            )
            for article, source_name, source_slug in rows
        ]

    @router.get("/ids", response_model=list[uuid.UUID])
    async def list_ids(
        db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
    ) -> list[uuid.UUID]:
        # Lets a listing page (e.g. the dashboard grid) mark which of its cards
        # are already favorited/saved with one request instead of one per card.
        # Must be registered before /{article_id} or "ids" would be parsed as a UUID.
        rows = (await db.execute(select(model.article_id).where(model.user_id == user.id))).scalars().all()
        return list(rows)

    @router.get("/{article_id}", response_model=CollectionStatusOut)
    async def get_status(
        article_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
    ) -> CollectionStatusOut:
        exists = await db.scalar(select(model.id).where(model.user_id == user.id, model.article_id == article_id))
        return CollectionStatusOut(active=exists is not None)

    @router.post("/{article_id}", response_model=CollectionStatusOut, status_code=201)
    async def add_item(
        article_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
    ) -> CollectionStatusOut:
        if not await db.get(Article, article_id):
            raise HTTPException(status_code=404, detail="Article not found")
        exists = await db.scalar(select(model.id).where(model.user_id == user.id, model.article_id == article_id))
        if not exists:
            db.add(model(user_id=user.id, article_id=article_id))
            await db.commit()
        return CollectionStatusOut(active=True)

    @router.delete("/{article_id}", response_model=CollectionStatusOut)
    async def remove_item(
        article_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
    ) -> CollectionStatusOut:
        row = await db.scalar(select(model).where(model.user_id == user.id, model.article_id == article_id))
        if row:
            await db.delete(row)
            await db.commit()
        return CollectionStatusOut(active=False)

    return router


favorites_router = _build_collection_router(Favorite, "/favorites", "favorites")
saved_router = _build_collection_router(SavedArticle, "/saved", "saved")
