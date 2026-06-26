import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.articles import _visible_articles_query, apply_article_filters
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.article import Article
from app.models.saved_article import SavedArticle
from app.models.saved_article_tag import SavedArticleTag
from app.models.source import Source
from app.models.tag import Tag
from app.models.user import User
from app.schemas.article import ArticleCardOut
from app.schemas.tag import SaveFilteredIn, SaveFilteredOut, TagCreateIn, TagOut

router = APIRouter(prefix="/tags", tags=["tags"])


async def _get_owned_tag(db: AsyncSession, user: User, tag_id: uuid.UUID) -> Tag:
    tag = await db.scalar(select(Tag).where(Tag.id == tag_id, Tag.user_id == user.id))
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    return tag


async def _get_owned_saved_article(db: AsyncSession, user: User, article_id: uuid.UUID) -> SavedArticle:
    saved = await db.scalar(
        select(SavedArticle).where(SavedArticle.user_id == user.id, SavedArticle.article_id == article_id)
    )
    if not saved:
        raise HTTPException(status_code=404, detail="Article is not saved")
    return saved


@router.get("", response_model=list[TagOut])
async def list_tags(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> list[TagOut]:
    tags = (await db.scalars(select(Tag).where(Tag.user_id == user.id).order_by(Tag.name))).all()
    return [TagOut(id=tag.id, name=tag.name) for tag in tags]


@router.post("", response_model=TagOut, status_code=201)
async def create_tag(
    body: TagCreateIn, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
) -> TagOut:
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Tag name cannot be empty")
    existing = await db.scalar(select(Tag).where(Tag.user_id == user.id, Tag.name == name))
    if existing:
        return TagOut(id=existing.id, name=existing.name)
    tag = Tag(user_id=user.id, name=name)
    db.add(tag)
    await db.commit()
    return TagOut(id=tag.id, name=tag.name)


@router.delete("/{tag_id}", status_code=204)
async def delete_tag(
    tag_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
) -> None:
    tag = await _get_owned_tag(db, user, tag_id)
    await db.delete(tag)
    await db.commit()


@router.get("/{tag_id}/articles", response_model=list[ArticleCardOut])
async def list_tag_articles(
    tag_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
) -> list[ArticleCardOut]:
    await _get_owned_tag(db, user, tag_id)
    stmt = (
        select(Article, Source.name, Source.slug)
        .join(SavedArticle, SavedArticle.article_id == Article.id)
        .join(SavedArticleTag, SavedArticleTag.saved_article_id == SavedArticle.id)
        .join(Source, Source.id == Article.source_id)
        .where(SavedArticle.user_id == user.id, SavedArticleTag.tag_id == tag_id)
        .order_by(SavedArticle.created_at.desc())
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


@router.get("/article/{article_id}", response_model=list[TagOut])
async def list_article_tags(
    article_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
) -> list[TagOut]:
    saved = await _get_owned_saved_article(db, user, article_id)
    stmt = (
        select(Tag)
        .join(SavedArticleTag, SavedArticleTag.tag_id == Tag.id)
        .where(SavedArticleTag.saved_article_id == saved.id)
        .order_by(Tag.name)
    )
    tags = (await db.scalars(stmt)).all()
    return [TagOut(id=tag.id, name=tag.name) for tag in tags]


@router.post("/article/{article_id}/{tag_id}", status_code=201)
async def assign_tag(
    article_id: uuid.UUID,
    tag_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    saved = await _get_owned_saved_article(db, user, article_id)
    await _get_owned_tag(db, user, tag_id)
    exists = await db.scalar(
        select(SavedArticleTag.id).where(
            SavedArticleTag.saved_article_id == saved.id, SavedArticleTag.tag_id == tag_id
        )
    )
    if not exists:
        db.add(SavedArticleTag(saved_article_id=saved.id, tag_id=tag_id))
        await db.commit()


@router.delete("/article/{article_id}/{tag_id}", status_code=204)
async def unassign_tag(
    article_id: uuid.UUID,
    tag_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    saved = await _get_owned_saved_article(db, user, article_id)
    row = await db.scalar(
        select(SavedArticleTag).where(
            SavedArticleTag.saved_article_id == saved.id, SavedArticleTag.tag_id == tag_id
        )
    )
    if row:
        await db.delete(row)
        await db.commit()


@router.post("/save-filtered", response_model=SaveFilteredOut, status_code=201)
async def save_filtered_as_tag(
    body: SaveFilteredIn, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
) -> SaveFilteredOut:
    name = body.tag_name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Tag name cannot be empty")

    filtered = await apply_article_filters(
        _visible_articles_query(),
        db,
        body.category,
        body.tag_ids,
        body.source,
        body.author,
        body.date_from,
        body.date_to,
        body.q,
        user,
    )
    id_subq = filtered.subquery()
    article_ids = (await db.scalars(select(id_subq.c.id))).all()
    if not article_ids:
        raise HTTPException(status_code=422, detail="No articles match the selected filters")

    tag = await db.scalar(select(Tag).where(Tag.user_id == user.id, Tag.name == name))
    if tag is None:
        tag = Tag(user_id=user.id, name=name)
        db.add(tag)
        await db.flush()

    existing_saved = (
        await db.scalars(
            select(SavedArticle).where(SavedArticle.user_id == user.id, SavedArticle.article_id.in_(article_ids))
        )
    ).all()
    existing_article_ids = {s.article_id for s in existing_saved}
    new_saved = [SavedArticle(user_id=user.id, article_id=aid) for aid in article_ids if aid not in existing_article_ids]
    db.add_all(new_saved)
    if new_saved:
        await db.flush()
    all_saved = list(existing_saved) + new_saved

    existing_links = set(
        await db.scalars(
            select(SavedArticleTag.saved_article_id).where(
                SavedArticleTag.tag_id == tag.id,
                SavedArticleTag.saved_article_id.in_([s.id for s in all_saved]),
            )
        )
    )
    db.add_all(
        SavedArticleTag(saved_article_id=s.id, tag_id=tag.id) for s in all_saved if s.id not in existing_links
    )

    await db.commit()
    return SaveFilteredOut(tag=TagOut(id=tag.id, name=tag.name), saved_count=len(article_ids))
