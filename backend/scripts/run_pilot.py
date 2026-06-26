import asyncio

from sqlalchemy import select

from app.db.session import async_session_factory
from app.models.source import Source
from app.scraping.pipeline import run_source


async def main() -> None:
    async with async_session_factory() as db:
        sources = (await db.scalars(select(Source))).all()
        for source in sources:
            run = await run_source(db, source)
            print(
                f"{source.slug:22s} status={run.status:10s} found={run.items_found:3d} "
                f"new={run.items_new:3d} failed={run.items_failed:3d} error={run.error_message}"
            )


if __name__ == "__main__":
    asyncio.run(main())
