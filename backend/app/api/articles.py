import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import distinct, false, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_optional_user
from app.core.categories import categorize
from app.db.session import get_db
from app.models.article import Article
from app.models.saved_article import SavedArticle
from app.models.saved_article_tag import SavedArticleTag
from app.models.source import Source
from app.models.user import User
from app.schemas.article import ArticleCardOut, ArticleDetailOut, PaginatedArticles

router = APIRouter(prefix="/articles", tags=["articles"])


def _owner_visibility(user: User | None):
    # Global (curated) sources are visible to everyone; a private source is
    # visible only to the user who added it.
    if user is None:
        return Source.owner_user_id.is_(None)
    return or_(Source.owner_user_id.is_(None), Source.owner_user_id == user.id)


def _visible_articles_query(user: User | None = None):
    return (
        select(Article, Source.name.label("source_name"), Source.slug.label("source_slug"))
        .join(Source, Source.id == Article.source_id)
        .where(Article.is_archived.is_(False), _owner_visibility(user))
    )


async def apply_article_filters(
    stmt,
    db: AsyncSession,
    category: list[str] | None,
    tag: list[uuid.UUID] | None,
    source: list[str] | None,
    author: str | None,
    date_from: date | None,
    date_to: date | None,
    q: str | None,
    user: User | None,
):
    # category and tag are OR'd together (e.g. "Politică OR my 'urgent' tag").
    # Either dimension being present at all means the caller deliberately
    # narrowed the view, so the combined OR falls back to false() rather than
    # silently showing everything when neither side ends up matching anything.
    if category or tag:
        conditions = []
        if category:
            raw_rows = (
                await db.execute(
                    select(distinct(Article.category))
                    .join(Source, Source.id == Article.source_id)
                    .where(_owner_visibility(user))
                )
            ).all()
            category_set = set(category)
            matching_raw = [r[0] for r in raw_rows if categorize(r[0]) in category_set]
            non_null = [v for v in matching_raw if v is not None]
            if non_null:
                conditions.append(Article.category.in_(non_null))
            if any(v is None for v in matching_raw):
                conditions.append(Article.category.is_(None))
        if tag and user:
            conditions.append(
                Article.id.in_(
                    select(SavedArticle.article_id)
                    .join(SavedArticleTag, SavedArticleTag.saved_article_id == SavedArticle.id)
                    .where(SavedArticle.user_id == user.id, SavedArticleTag.tag_id.in_(tag))
                )
            )
        stmt = stmt.where(or_(*conditions)) if conditions else stmt.where(false())
    if source:
        stmt = stmt.where(Source.slug.in_(source))
    if author:
        stmt = stmt.where(Article.author.ilike(f"%{author}%"))
    if date_from:
        stmt = stmt.where(Article.published_at >= date_from)
    if date_to:
        stmt = stmt.where(Article.published_at <= date_to)
    if q:
        stmt = stmt.where(Article.search_vector.op("@@")(func.plainto_tsquery("romanian", q)))
    return stmt


@router.get("", response_model=PaginatedArticles)
async def list_articles(
    db: AsyncSession = Depends(get_db),
    category: list[str] | None = Query(default=None),
    tag: list[uuid.UUID] | None = Query(default=None),
    source: list[str] | None = Query(default=None),
    author: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = None,
    sentiment_score: str | None = None,  # accepted, no-op in MVP (no sentiment analysis yet)
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User | None = Depends(get_optional_user),
) -> PaginatedArticles:
    stmt = await apply_article_filters(
        _visible_articles_query(user), db, category, tag, source, author, date_from, date_to, q, user
    )

    total = await db.scalar(select(func.count()).select_from(stmt.subquery()))

    stmt = stmt.order_by(Article.published_at.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).all()

    items = [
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
    return PaginatedArticles(items=items, total=total or 0, page=page, page_size=page_size)


@router.get("/{article_id}", response_model=ArticleDetailOut)
async def get_article(
    article_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User | None = Depends(get_optional_user)
) -> ArticleDetailOut:
    stmt = (
        select(Article, Source.name, Source.slug, Source.homepage_url)
        .join(Source, Source.id == Article.source_id)
        .where(Article.id == article_id, Article.is_archived.is_(False), _owner_visibility(user))
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Article not found")
    article, source_name, source_slug, source_homepage_url = row
    return ArticleDetailOut(
        id=article.id,
        title=article.title,
        summary=article.summary,
        author=article.author,
        category=article.category,
        thumbnail_url=article.thumbnail_url,
        published_at=article.published_at,
        url=article.url,
        source_name=source_name,
        source_slug=source_slug,
        source_homepage_url=source_homepage_url,
    )


@router.get("/{article_id}/similar", response_model=list[ArticleCardOut])
async def get_similar_articles(
    article_id: uuid.UUID,
    limit: int = Query(default=6, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> list[ArticleCardOut]:
    target = await db.get(Article, article_id)
    if not target:
        raise HTTPException(status_code=404, detail="Article not found")

    stmt = (
        _visible_articles_query(user)
        .where(
            Article.id != article_id,
            (Article.category == target.category) | (Article.source_id == target.source_id),
        )
        .order_by(Article.published_at.desc())
        .limit(limit)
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
