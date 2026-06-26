import asyncio
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.article import Article
from app.models.scrape_run import ScrapeRun, ScrapeRunItem
from app.models.source import Source
from app.scraping.dedup import url_hash
from app.scraping.discovery import CandidateArticle, discover
from app.scraping.extractor import extract_metadata_only


async def _resolve_fields(source: Source, candidate: CandidateArticle) -> CandidateArticle | None:
    """RSS candidates already carry everything needed straight from the feed entry.
    Only html_fallback candidates (URL only, no feed data) need an extra lightweight
    metadata-only fetch — never a full-body fetch (legal/scope constraint)."""
    if source.scrape_strategy != "html_fallback":
        return candidate

    extracted = await asyncio.to_thread(
        extract_metadata_only, candidate.url, fallback_published_at=candidate.published_at
    )
    if not extracted:
        return None
    return CandidateArticle(
        url=candidate.url,
        title=extracted.title,
        published_at=extracted.published_at,
        summary=extracted.summary,
        thumbnail_url=extracted.thumbnail_url,
        author=extracted.author,
        category=extracted.category,
    )


async def run_source(db: AsyncSession, source: Source) -> ScrapeRun:
    run = ScrapeRun(source_id=source.id, status="running")
    db.add(run)
    await db.commit()

    try:
        candidates = await asyncio.to_thread(discover, source)
    except Exception as exc:
        run.status = "failed"
        run.finished_at = datetime.now(timezone.utc)
        run.error_message = str(exc)
        await db.commit()
        return run

    run.items_found = len(candidates)

    for candidate in candidates:
        hashed = url_hash(candidate.url)
        existing = await db.scalar(select(Article.id).where(Article.url_hash == hashed))
        if existing:
            db.add(ScrapeRunItem(scrape_run_id=run.id, url=candidate.url, outcome="duplicate"))
            continue

        try:
            resolved = await _resolve_fields(source, candidate)
        except Exception as exc:
            run.items_failed += 1
            db.add(
                ScrapeRunItem(
                    scrape_run_id=run.id, url=candidate.url, outcome="extraction_failed", error_message=str(exc)
                )
            )
            continue

        if not resolved or not resolved.title or not resolved.published_at:
            run.items_failed += 1
            db.add(ScrapeRunItem(scrape_run_id=run.id, url=candidate.url, outcome="extraction_failed"))
            continue

        stmt = (
            insert(Article)
            .values(
                source_id=source.id,
                url=resolved.url,
                url_hash=hashed,
                title=resolved.title,
                author=resolved.author,
                category=resolved.category or source.category_default,
                thumbnail_url=resolved.thumbnail_url,
                summary=resolved.summary,
                published_at=resolved.published_at,
            )
            .on_conflict_do_nothing(index_elements=["url_hash"])
        )

        try:
            async with db.begin_nested():
                result = await db.execute(stmt)
        except Exception as exc:
            run.items_failed += 1
            db.add(
                ScrapeRunItem(
                    scrape_run_id=run.id, url=candidate.url, outcome="extraction_failed", error_message=str(exc)
                )
            )
            continue

        if result.rowcount:
            run.items_new += 1
            db.add(ScrapeRunItem(scrape_run_id=run.id, url=candidate.url, outcome="inserted"))
        else:
            db.add(ScrapeRunItem(scrape_run_id=run.id, url=candidate.url, outcome="duplicate"))

    run.status = "success" if run.items_failed == 0 else "partial"
    run.finished_at = datetime.now(timezone.utc)
    await db.commit()
    return run
