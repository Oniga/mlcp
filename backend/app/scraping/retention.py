from datetime import datetime, timedelta, timezone

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.article import Article

RETENTION_DAYS = 30


async def archive_old_articles(db: AsyncSession) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=RETENTION_DAYS)
    result = await db.execute(
        update(Article)
        .where(Article.published_at < cutoff, Article.is_archived.is_(False))
        .values(is_archived=True)
    )
    await db.commit()
    return result.rowcount
