from fastapi import Depends, Header, HTTPException
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User


async def _resolve_user(authorization: str | None, db: AsyncSession) -> User | None:
    """Tries the bearer token as a JWT access token first (registered users);
    falls back to the opaque `guest_token` lookup (guest sessions never expire
    and were never JWTs to begin with, so decode_token simply raises for them)."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.removeprefix("Bearer ").strip()
    try:
        user_id = decode_token(token, expected_type="access")
    except (JWTError, ValueError):
        return (await db.execute(select(User).where(User.guest_token == token))).scalar_one_or_none()
    return await db.get(User, user_id)


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Resolves the current guest or registered user from a bearer token
    (either an opaque guest token or a JWT access token — see _resolve_user)."""
    user = await _resolve_user(authorization, db)
    if not user:
        raise HTTPException(status_code=401, detail="Missing, invalid, or expired session")
    return user


async def get_optional_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """Same lookup as get_current_user, but for public endpoints (e.g. GET
    /articles) that personalize results (tag filtering, private sources) when
    a session exists, instead of requiring one."""
    return await _resolve_user(authorization, db)


async def get_current_admin_user(user: User = Depends(get_current_user)) -> User:
    """Admin status is manually seeded on the user row (see scripts/seed_admin.py)
    — there is no self-serve admin signup."""
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
