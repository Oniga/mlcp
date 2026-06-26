import uuid

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import UUIDPKMixin


class SavedArticleTag(UUIDPKMixin, Base):
    """Links a tag to a saved article. Cascades from both sides: unsaving an
    article or deleting a tag drops the assignment automatically."""

    __tablename__ = "saved_article_tags"
    __table_args__ = (UniqueConstraint("saved_article_id", "tag_id", name="uq_saved_article_tag"),)

    saved_article_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("saved_articles.id", ondelete="CASCADE"), index=True
    )
    tag_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), index=True)
