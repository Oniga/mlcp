import uuid
from datetime import datetime

from pydantic import BaseModel


class AdminSourceOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    homepage_url: str
    rss_url: str | None
    category_default: str | None
    logo_url: str | None
    is_enabled: bool
    fetch_interval_minutes: int


class AdminSourceCreateIn(BaseModel):
    name: str | None = None
    homepage_url: str
    rss_url: str | None = None
    category_default: str | None = None
    logo_url: str | None = None
    fetch_interval_minutes: int = 10


class AdminSourceUpdateIn(BaseModel):
    name: str | None = None
    rss_url: str | None = None
    category_default: str | None = None
    logo_url: str | None = None
    is_enabled: bool | None = None
    fetch_interval_minutes: int | None = None


class SourceMonitoringOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    is_enabled: bool
    last_run_at: datetime | None
    last_run_status: str | None
    last_run_error: str | None
    last_success_at: datetime | None
    failed_run_count: int


class ScrapeRunOut(BaseModel):
    id: uuid.UUID
    started_at: datetime
    finished_at: datetime | None
    status: str
    items_found: int
    items_new: int
    items_failed: int
    error_message: str | None


class ScrapeRunItemOut(BaseModel):
    id: uuid.UUID
    url: str
    outcome: str
    error_message: str | None
