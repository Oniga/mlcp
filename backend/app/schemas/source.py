import uuid

from pydantic import BaseModel


class MySourceOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    homepage_url: str
    rss_url: str | None


class AddSourceIn(BaseModel):
    homepage_url: str
