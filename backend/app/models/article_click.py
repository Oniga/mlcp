import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import UUIDPKMixin


class ArticleClick(UUIDPKMixin, Base):
    """One row per click on the 'read on source' outbound link — logged by the
    public /go/{article_id} redirect endpoint, never by the frontend directly,
    so it can't be skipped by an aborted client-side fetch racing navigation."""

    __tablename__ = "article_clicks"

    article_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("articles.id", ondelete="CASCADE"), index=True
    )
    clicked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
