import uuid

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Source(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "sources"
    __table_args__ = (
        # Slug/name only need to be unique among global (admin-curated) sources;
        # private per-user sources are scoped by owner_user_id instead.
        Index("uq_sources_global_slug", "slug", unique=True, postgresql_where="owner_user_id IS NULL"),
        Index("uq_sources_global_name", "name", unique=True, postgresql_where="owner_user_id IS NULL"),
        UniqueConstraint("owner_user_id", "homepage_url", name="uq_sources_owner_homepage"),
    )

    name: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(120))
    homepage_url: Mapped[str] = mapped_column(String(500))
    rss_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    scrape_strategy: Mapped[str] = mapped_column(String(20), default="rss_then_html")
    link_selector: Mapped[str | None] = mapped_column(String(500), nullable=True)
    category_default: Mapped[str | None] = mapped_column(String(60), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    fetch_interval_minutes: Mapped[int] = mapped_column(Integer, default=10)
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
