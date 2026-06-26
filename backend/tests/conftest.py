import os
import uuid
from datetime import datetime, timezone

# Must happen before any `app.*` import — pydantic-settings reads DATABASE_URL
# at Settings() instantiation time, which is triggered the moment app.core.config
# (or anything importing it) is first imported.
os.environ["DATABASE_URL"] = "postgresql+asyncpg://postgres:postgres@localhost:5432/mlcp_test"

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

import app.models  # noqa: E402,F401  ensures every model is registered on Base.metadata
from app.db.base import Base  # noqa: E402
from app.db.session import async_session_factory, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.article import Article  # noqa: E402
from app.models.source import Source  # noqa: E402


@pytest_asyncio.fixture(scope="session", autouse=True)
async def _schema():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def _clean_tables():
    # Runs before every test so each one starts from an empty database,
    # regardless of what an earlier test left behind.
    table_names = ", ".join(t.name for t in Base.metadata.sorted_tables)
    async with engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {table_names} CASCADE"))


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def db_session():
    async with async_session_factory() as session:
        yield session


async def make_source(db: AsyncSession, **overrides) -> Source:
    defaults = dict(
        name=f"Test Source {uuid.uuid4().hex[:8]}",
        slug=f"test-source-{uuid.uuid4().hex[:8]}",
        homepage_url="https://example.com/",
        rss_url="https://example.com/rss",
        scrape_strategy="rss",
        is_enabled=True,
    )
    defaults.update(overrides)
    source = Source(**defaults)
    db.add(source)
    await db.flush()
    return source


async def make_article(db: AsyncSession, source: Source, **overrides) -> Article:
    defaults = dict(
        source_id=source.id,
        url=f"https://example.com/{uuid.uuid4().hex}",
        url_hash=uuid.uuid4().hex,
        title="Test Article",
        summary="Test summary",
        published_at=datetime.now(timezone.utc),
    )
    defaults.update(overrides)
    article = Article(**defaults)
    db.add(article)
    await db.flush()
    return article
