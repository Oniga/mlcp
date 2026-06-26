import asyncio

from sqlalchemy import select

from app.db.session import async_session_factory
from app.models.article import Article
from app.scraping.discovery import truncate_summary

# One-off backfill after lowering _SUMMARY_MAX_LENGTH (500 -> 120) to stay inside
# the Legea 8/1996 (Legea 69/2022) "very short extract" safe harbor. Existing rows
# were truncated under the old limit and need re-truncating to the new one.


async def retruncate() -> None:
    async with async_session_factory() as db:
        rows = (await db.scalars(select(Article).where(Article.summary.isnot(None)))).all()
        updated = 0
        for article in rows:
            new_summary = truncate_summary(article.summary)
            if new_summary != article.summary:
                article.summary = new_summary
                updated += 1
        await db.commit()
        print(f"Re-truncated {updated} of {len(rows)} article summaries to the new 120-char limit.")


if __name__ == "__main__":
    asyncio.run(retruncate())
