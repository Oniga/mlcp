from dataclasses import dataclass
from datetime import datetime, timezone

import trafilatura
from trafilatura.metadata import extract_metadata

_SUMMARY_LENGTH = 280


@dataclass
class ExtractedMetadata:
    title: str
    author: str | None
    category: str | None
    thumbnail_url: str | None
    summary: str | None
    published_at: datetime


def _parse_date(raw_date: str | None) -> datetime | None:
    if not raw_date:
        return None
    try:
        return datetime.strptime(raw_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def extract_metadata_only(url: str, fallback_published_at: datetime | None) -> ExtractedMetadata | None:
    """Lightweight <head>-only metadata fetch — used solely by the rare html_fallback
    strategy. Never extracts/stores full article body text (legal/scope constraint:
    MLCP only ever shows a title + short snippet, linking out for the rest)."""
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        return None

    doc = extract_metadata(downloaded, default_url=url)
    if not doc or not doc.title:
        return None

    published_at = _parse_date(doc.date) or fallback_published_at
    if not published_at:
        return None

    categories = doc.categories or []
    summary = doc.description
    if summary and len(summary) > _SUMMARY_LENGTH:
        summary = summary[:_SUMMARY_LENGTH].rsplit(" ", 1)[0] + "…"

    return ExtractedMetadata(
        title=doc.title,
        author=doc.author,
        category=categories[0] if categories else None,
        thumbnail_url=doc.image,
        summary=summary,
        published_at=published_at,
    )
