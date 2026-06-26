import secrets

from fastapi import APIRouter, Depends, HTTPException
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AccessTokenOut,
    GuestSessionOut,
    MeOut,
    RefreshIn,
    SigninIn,
    SignupIn,
    TokenPairOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/guest", response_model=GuestSessionOut)
async def create_guest_session(db: AsyncSession = Depends(get_db)) -> GuestSessionOut:
    user = User(display_name="Oaspete", is_guest=True, guest_token=secrets.token_urlsafe(32))
    db.add(user)
    await db.commit()
    return GuestSessionOut(guest_token=user.guest_token)


def _token_pair(user: User) -> TokenPairOut:
    return TokenPairOut(access_token=create_access_token(user.id), refresh_token=create_refresh_token(user.id))


@router.post("/signup", response_model=TokenPairOut, status_code=201)
async def signup(body: SignupIn, db: AsyncSession = Depends(get_db)) -> TokenPairOut:
    existing = await db.scalar(select(User).where(User.email == body.email))
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user: User | None = None
    if body.guest_token:
        candidate = await db.scalar(
            select(User).where(User.guest_token == body.guest_token, User.is_guest.is_(True), User.email.is_(None))
        )
        if candidate:
            user = candidate

    if user is None:
        user = User(is_guest=False)
        db.add(user)

    user.email = body.email
    user.hashed_password = hash_password(body.password)
    user.display_name = body.display_name
    user.is_guest = False
    await db.commit()
    return _token_pair(user)


@router.post("/signin", response_model=TokenPairOut)
async def signin(body: SigninIn, db: AsyncSession = Depends(get_db)) -> TokenPairOut:
    user = await db.scalar(select(User).where(User.email == body.email))
    if not user or not user.hashed_password or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return _token_pair(user)


@router.post("/refresh", response_model=AccessTokenOut)
async def refresh(body: RefreshIn, db: AsyncSession = Depends(get_db)) -> AccessTokenOut:
    try:
        user_id = decode_token(body.refresh_token, expected_type="refresh")
    except (JWTError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token") from exc
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    return AccessTokenOut(access_token=create_access_token(user.id))


@router.get("/me", response_model=MeOut)
async def me(user: User = Depends(get_current_user)) -> MeOut:
    return MeOut(
        id=user.id, email=user.email, display_name=user.display_name, is_guest=user.is_guest, is_admin=user.is_admin
    )
