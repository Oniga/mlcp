import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models.scrape_run import ScrapeRun, ScrapeRunItem
from app.models.source import Source
from app.models.user import User
from app.schemas.admin import ScrapeRunItemOut, ScrapeRunOut, SourceMonitoringOut

router = APIRouter(prefix="/admin/monitoring", tags=["admin"])


async def _gather_monitoring(db: AsyncSession, sources: list[Source]) -> list[SourceMonitoringOut]:
    """Shared by the JSON admin API and the server-rendered admin-ui dashboard."""
    source_ids = [s.id for s in sources]

    latest_stmt = (
        select(ScrapeRun.source_id, ScrapeRun.started_at, ScrapeRun.status, ScrapeRun.error_message)
        .where(ScrapeRun.source_id.in_(source_ids))
        .order_by(ScrapeRun.source_id, ScrapeRun.started_at.desc())
        .distinct(ScrapeRun.source_id)
    )
    latest_by_source = {row.source_id: row for row in (await db.execute(latest_stmt)).all()}

    success_stmt = (
        select(ScrapeRun.source_id, ScrapeRun.started_at)
        .where(ScrapeRun.source_id.in_(source_ids), ScrapeRun.status == "success")
        .order_by(ScrapeRun.source_id, ScrapeRun.started_at.desc())
        .distinct(ScrapeRun.source_id)
    )
    last_success_by_source = {row.source_id: row.started_at for row in (await db.execute(success_stmt)).all()}

    failed_stmt = (
        select(ScrapeRun.source_id, func.count().label("cnt"))
        .where(ScrapeRun.source_id.in_(source_ids), ScrapeRun.status == "failed")
        .group_by(ScrapeRun.source_id)
    )
    failed_count_by_source = {row.source_id: row.cnt for row in (await db.execute(failed_stmt)).all()}

    result = []
    for source in sources:
        latest = latest_by_source.get(source.id)
        result.append(
            SourceMonitoringOut(
                id=source.id,
                name=source.name,
                slug=source.slug,
                is_enabled=source.is_enabled,
                last_run_at=latest.started_at if latest else None,
                last_run_status=latest.status if latest else None,
                last_run_error=latest.error_message if latest else None,
                last_success_at=last_success_by_source.get(source.id),
                failed_run_count=failed_count_by_source.get(source.id, 0),
            )
        )
    return result


async def _recent_runs(db: AsyncSession, source_id: uuid.UUID, limit: int = 20) -> list[ScrapeRun]:
    return list(
        (
            await db.scalars(
                select(ScrapeRun)
                .where(ScrapeRun.source_id == source_id)
                .order_by(ScrapeRun.started_at.desc())
                .limit(limit)
            )
        ).all()
    )


async def _run_items(db: AsyncSession, run_id: uuid.UUID) -> list[ScrapeRunItem]:
    return list((await db.scalars(select(ScrapeRunItem).where(ScrapeRunItem.scrape_run_id == run_id))).all())


def _run_out(r: ScrapeRun) -> ScrapeRunOut:
    return ScrapeRunOut(
        id=r.id,
        started_at=r.started_at,
        finished_at=r.finished_at,
        status=r.status,
        items_found=r.items_found,
        items_new=r.items_new,
        items_failed=r.items_failed,
        error_message=r.error_message,
    )


@router.get("", response_model=list[SourceMonitoringOut])
async def list_monitoring(
    db: AsyncSession = Depends(get_db), _admin: User = Depends(get_current_admin_user)
) -> list[SourceMonitoringOut]:
    sources = (
        await db.scalars(select(Source).where(Source.owner_user_id.is_(None)).order_by(Source.name))
    ).all()
    return await _gather_monitoring(db, list(sources))


@router.get("/{source_id}/runs", response_model=list[ScrapeRunOut])
async def list_source_runs(
    source_id: uuid.UUID, db: AsyncSession = Depends(get_db), _admin: User = Depends(get_current_admin_user)
) -> list[ScrapeRunOut]:
    source = await db.get(Source, source_id)
    if not source or source.owner_user_id is not None:
        raise HTTPException(status_code=404, detail="Source not found")
    runs = await _recent_runs(db, source_id)
    return [_run_out(r) for r in runs]


@router.get("/runs/{run_id}/items", response_model=list[ScrapeRunItemOut])
async def list_run_items(
    run_id: uuid.UUID, db: AsyncSession = Depends(get_db), _admin: User = Depends(get_current_admin_user)
) -> list[ScrapeRunItemOut]:
    run = await db.get(ScrapeRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    items = await _run_items(db, run_id)
    return [ScrapeRunItemOut(id=i.id, url=i.url, outcome=i.outcome, error_message=i.error_message) for i in items]
