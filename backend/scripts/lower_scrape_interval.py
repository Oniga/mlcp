import asyncio

from sqlalchemy import update

from app.db.session import async_session_factory
from app.models.source import Source

# One-off backfill after lowering the default fetch_interval_minutes 30 -> 10.
# Applies to every source (global and private) still on the old 30-minute default.


async def lower_interval() -> None:
    async with async_session_factory() as db:
        result = await db.execute(
            update(Source).where(Source.fetch_interval_minutes == 30).values(fetch_interval_minutes=10)
        )
        await db.commit()
        print(f"Lowered fetch_interval_minutes to 10 for {result.rowcount} sources.")


if __name__ == "__main__":
    asyncio.run(lower_interval())
