import uuid

from pydantic import BaseModel, EmailStr


class GuestSessionOut(BaseModel):
    guest_token: str


class SignupIn(BaseModel):
    email: EmailStr
    password: str
    display_name: str
    guest_token: str | None = None


class SigninIn(BaseModel):
    email: EmailStr
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokenPairOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AccessTokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MeOut(BaseModel):
    id: uuid.UUID
    email: str | None
    display_name: str
    is_guest: bool
    is_admin: bool
