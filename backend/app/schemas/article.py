import uuid
from datetime import datetime

from pydantic import BaseModel


class ArticleCardOut(BaseModel):
    id: uuid.UUID
    title: str
    summary: str | None
    thumbnail_url: str | None
    author: str | None
    category: str | None
    published_at: datetime
    source_name: str
    source_slug: str


class ArticleDetailOut(BaseModel):
    id: uuid.UUID
    title: str
    summary: str | None
    author: str | None
    category: str | None
    thumbnail_url: str | None
    published_at: datetime
    url: str
    source_name: str
    source_slug: str
    source_homepage_url: str


class PaginatedArticles(BaseModel):
    items: list[ArticleCardOut]
    total: int
    page: int
    page_size: int
