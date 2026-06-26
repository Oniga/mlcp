import uuid
from datetime import date

from pydantic import BaseModel


class TagOut(BaseModel):
    id: uuid.UUID
    name: str


class TagCreateIn(BaseModel):
    name: str


class SaveFilteredIn(BaseModel):
    tag_name: str
    category: list[str] | None = None
    tag_ids: list[uuid.UUID] | None = None
    source: list[str] | None = None
    author: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    q: str | None = None


class SaveFilteredOut(BaseModel):
    tag: TagOut
    saved_count: int
