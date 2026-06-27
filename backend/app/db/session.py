from collections.abc import AsyncGenerator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings


def _engine_url_and_connect_args(raw_url: str) -> tuple[str, dict]:
    # asyncpg's connect() has no `sslmode` kwarg, so a hosted Postgres DSN
    # (Neon, Render, etc. all default to `?sslmode=require`) crashes the
    # engine at startup unless translated into asyncpg's own `ssl` arg.
    parts = urlsplit(raw_url)
    query = dict(parse_qsl(parts.query))
    sslmode = query.pop("sslmode", None)
    connect_args = {"ssl": True} if sslmode and sslmode != "disable" else {}
    clean_url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))
    return clean_url, connect_args


_url, _connect_args = _engine_url_and_connect_args(settings.database_url)
engine = create_async_engine(_url, pool_pre_ping=True, connect_args=_connect_args)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session
