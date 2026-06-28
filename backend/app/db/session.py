from collections.abc import AsyncGenerator
from urllib.parse import parse_qsl, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings


def _engine_url_and_connect_args(raw_url: str) -> tuple[str, dict]:
    # Hosted Postgres DSNs (Neon, Render, etc.) carry libpq-only query params
    # asyncpg's connect() doesn't accept (`sslmode`, `channel_binding`, ...) —
    # drop the whole query string and translate `sslmode` into asyncpg's own
    # `ssl` connect arg, instead of crashing the engine at startup.
    # `statement_cache_size=0` is forced unconditionally: Neon's pooled
    # endpoint (PgBouncer in transaction mode) breaks asyncpg's server-side
    # prepared-statement cache ("prepared statement ... does not exist"),
    # and disabling it costs nothing meaningful at this app's traffic level.
    parts = urlsplit(raw_url)
    query = dict(parse_qsl(parts.query))
    sslmode = query.get("sslmode")
    connect_args: dict = {"statement_cache_size": 0}
    if sslmode and sslmode != "disable":
        connect_args["ssl"] = True
    clean_url = urlunsplit((parts.scheme, parts.netloc, parts.path, "", parts.fragment))
    return clean_url, connect_args


_url, _connect_args = _engine_url_and_connect_args(settings.database_url)
engine = create_async_engine(_url, pool_pre_ping=True, connect_args=_connect_args)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session
