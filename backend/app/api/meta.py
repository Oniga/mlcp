from fastapi import APIRouter, Depends
from sqlalchemy import distinct, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_optional_user
from app.core.categories import CATEGORY_DISPLAY_ORDER, OTHER_CATEGORY, categorize
from app.db.session import get_db
from app.models.article import Article
from app.models.source import Source
from app.models.user import User

router = APIRouter(tags=["meta"])


@router.get("/sources")
async def list_sources(
    db: AsyncSession = Depends(get_db), user: User | None = Depends(get_optional_user)
) -> list[dict]:
    visibility = Source.owner_user_id.is_(None)
    if user:
        visibility = or_(visibility, Source.owner_user_id == user.id)
    rows = (await db.execute(select(Source.name, Source.slug).where(visibility).order_by(Source.name))).all()
    return [{"name": name, "slug": slug} for name, slug in rows]


@router.get("/categories")
async def list_categories(db: AsyncSession = Depends(get_db)) -> list[str]:
    rows = (
        await db.execute(
            select(distinct(Article.category))
            .join(Source, Source.id == Article.source_id)
            .where(Source.owner_user_id.is_(None))
        )
    ).all()
    present_buckets = {categorize(r[0]) for r in rows}
    ordered = [bucket for bucket in CATEGORY_DISPLAY_ORDER if bucket in present_buckets]
    if OTHER_CATEGORY in present_buckets:
        ordered.append(OTHER_CATEGORY)
    return ordered
