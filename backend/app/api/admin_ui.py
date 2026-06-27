import uuid
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, BackgroundTasks, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from jose import JWTError
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.admin_monitoring import _gather_monitoring, _recent_runs, _run_items, _run_out
from app.api.admin_sources import _create_global_source, _get_global_source, _scrape_new_source, _update_global_source
from app.core.config import settings
from app.core.security import create_refresh_token, decode_token, verify_password
from app.db.session import get_db
from app.models.article import Article
from app.models.article_click import ArticleClick
from app.models.favorite import Favorite
from app.models.feedback import Feedback
from app.models.saved_article import SavedArticle
from app.models.scrape_run import ScrapeRun
from app.models.source import Source
from app.models.tag import Tag
from app.models.user import User
from app.schemas.admin import AdminSourceCreateIn, AdminSourceUpdateIn

router = APIRouter(prefix="/admin-ui", tags=["admin-ui"])
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "templates"))

SESSION_COOKIE = "mlcp_admin_session"


async def _current_admin(request: Request, db: AsyncSession) -> User | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    try:
        user_id = decode_token(token, expected_type="refresh")
    except (JWTError, ValueError):
        return None
    user = await db.get(User, user_id)
    if not user or not user.is_admin:
        return None
    return user


def _login_redirect() -> RedirectResponse:
    return RedirectResponse("/admin-ui/login", status_code=303)


@router.get("/login", response_class=HTMLResponse)
async def login_form(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request, "admin/login.html", {"show_nav": False, "error": request.query_params.get("error")}
    )


@router.post("/login")
async def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    user = await db.scalar(select(User).where(User.email == email))
    if not user or not user.hashed_password or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            request, "admin/login.html", {"show_nav": False, "error": "Email sau parolă incorectă."}
        )
    if not user.is_admin:
        return templates.TemplateResponse(
            request, "admin/login.html", {"show_nav": False, "error": "Acest cont nu are drepturi de admin."}
        )
    response = RedirectResponse("/admin-ui", status_code=303)
    response.set_cookie(
        SESSION_COOKIE,
        create_refresh_token(user.id),
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
        path="/admin-ui",
        max_age=60 * 60 * 24 * 30,
    )
    return response


@router.post("/logout")
async def logout() -> RedirectResponse:
    response = _login_redirect()
    response.delete_cookie(SESSION_COOKIE, path="/admin-ui")
    return response


@router.get("", response_class=HTMLResponse)
async def dashboard(request: Request, db: AsyncSession = Depends(get_db)):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    sources = (
        await db.scalars(select(Source).where(Source.owner_user_id.is_(None)).order_by(Source.name))
    ).all()
    monitoring = await _gather_monitoring(db, list(sources))
    return templates.TemplateResponse(
        request,
        "admin/sources.html",
        {
            "show_nav": True,
            "sources": monitoring,
            "error": request.query_params.get("error"),
            "message": request.query_params.get("message"),
        },
    )


@router.post("/sources")
async def create_source_ui(
    request: Request,
    background_tasks: BackgroundTasks,
    homepage_url: str = Form(...),
    name: str = Form(""),
    rss_url: str = Form(""),
    category_default: str = Form(""),
    fetch_interval_minutes: int = Form(10),
    db: AsyncSession = Depends(get_db),
):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    try:
        body = AdminSourceCreateIn(
            name=name or None,
            homepage_url=homepage_url,
            rss_url=rss_url or None,
            category_default=category_default or None,
            fetch_interval_minutes=fetch_interval_minutes,
        )
        source = await _create_global_source(db, body)
    except Exception as exc:
        detail = getattr(exc, "detail", str(exc))
        return RedirectResponse(f"/admin-ui?error={detail}", status_code=303)
    background_tasks.add_task(_scrape_new_source, source.id)
    return RedirectResponse("/admin-ui?message=Sursă adăugată.", status_code=303)


@router.post("/sources/{source_id}/toggle")
async def toggle_source_ui(request: Request, source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    try:
        source = await _get_global_source(db, source_id)
    except Exception as exc:
        detail = getattr(exc, "detail", str(exc))
        return RedirectResponse(f"/admin-ui?error={detail}", status_code=303)
    await _update_global_source(db, source, AdminSourceUpdateIn(is_enabled=not source.is_enabled))
    return RedirectResponse("/admin-ui", status_code=303)


@router.post("/sources/{source_id}/edit")
async def edit_source_ui(
    request: Request,
    source_id: uuid.UUID,
    name: str = Form(...),
    rss_url: str = Form(""),
    category_default: str = Form(""),
    fetch_interval_minutes: int = Form(10),
    db: AsyncSession = Depends(get_db),
):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    try:
        source = await _get_global_source(db, source_id)
        body = AdminSourceUpdateIn(
            name=name,
            rss_url=rss_url or None,
            category_default=category_default or None,
            fetch_interval_minutes=fetch_interval_minutes,
        )
        await _update_global_source(db, source, body)
    except Exception as exc:
        detail = getattr(exc, "detail", str(exc))
        return RedirectResponse(f"/admin-ui/sources/{source_id}?error={detail}", status_code=303)
    return RedirectResponse(f"/admin-ui/sources/{source_id}?message=Salvat.", status_code=303)


@router.post("/sources/{source_id}/delete")
async def delete_source_ui(request: Request, source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    try:
        source = await _get_global_source(db, source_id)
    except Exception as exc:
        detail = getattr(exc, "detail", str(exc))
        return RedirectResponse(f"/admin-ui?error={detail}", status_code=303)
    await db.delete(source)
    await db.commit()
    return RedirectResponse("/admin-ui?message=Sursă ștearsă.", status_code=303)


@router.get("/sources/{source_id}", response_class=HTMLResponse)
async def source_detail_ui(request: Request, source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    try:
        source = await _get_global_source(db, source_id)
    except Exception:
        return RedirectResponse("/admin-ui?error=Source not found", status_code=303)
    runs = await _recent_runs(db, source_id)
    return templates.TemplateResponse(
        request,
        "admin/source_detail.html",
        {
            "show_nav": True,
            "source": source,
            "runs": runs,
            "error": request.query_params.get("error"),
            "message": request.query_params.get("message"),
        },
    )


@router.get("/sources/{source_id}/runs/{run_id}", response_class=HTMLResponse)
async def run_detail_ui(
    request: Request, source_id: uuid.UUID, run_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    try:
        source = await _get_global_source(db, source_id)
    except Exception:
        return RedirectResponse("/admin-ui?error=Source not found", status_code=303)
    run = await db.get(ScrapeRun, run_id)
    if not run or run.source_id != source_id:
        return RedirectResponse(f"/admin-ui/sources/{source_id}?error=Run not found", status_code=303)
    items = await _run_items(db, run_id)
    return templates.TemplateResponse(
        request,
        "admin/run_detail.html",
        {"show_nav": True, "source": source, "run": _run_out(run), "items": items},
    )


@router.get("/feedback", response_class=HTMLResponse)
async def feedback_list_ui(request: Request, db: AsyncSession = Depends(get_db)):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    stmt = (
        select(Feedback, User.email, User.display_name)
        .outerjoin(User, User.id == Feedback.user_id)
        .order_by(Feedback.created_at.desc())
    )
    rows = (await db.execute(stmt)).all()
    items = [
        {
            "id": f.id,
            "title": f.title,
            "suggestion": f.suggestion,
            "status": f.status,
            "created_at": f.created_at,
            "submitted_by": email or display_name or "Anonim",
        }
        for f, email, display_name in rows
    ]
    return templates.TemplateResponse(
        request, "admin/feedback.html", {"show_nav": True, "items": items}
    )


@router.post("/feedback/{feedback_id}/status")
async def feedback_status_ui(
    request: Request, feedback_id: uuid.UUID, status: str = Form(...), db: AsyncSession = Depends(get_db)
):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    if status not in {"new", "reviewed", "archived"}:
        return RedirectResponse("/admin-ui/feedback?error=Stare invalidă.", status_code=303)
    feedback = await db.get(Feedback, feedback_id)
    if feedback:
        feedback.status = status
        await db.commit()
    return RedirectResponse("/admin-ui/feedback", status_code=303)


_USER_SORT_COLUMNS = ("account", "type", "tags", "favorites", "saved", "created_at")


def _user_sort_href(q: str, account_type: str, sort_col: str, current_sort: str, current_dir: str) -> str:
    next_dir = "asc" if (current_sort == sort_col and current_dir == "desc") else "desc"
    params: dict[str, str] = {"sort": sort_col, "dir": next_dir}
    if q:
        params["q"] = q
    if account_type != "all":
        params["type"] = account_type
    return "/admin-ui/users?" + urlencode(params)


@router.get("/users", response_class=HTMLResponse)
async def users_list_ui(
    request: Request,
    q: str = "",
    type: str = "all",
    sort: str = "created_at",
    dir: str = "desc",
    db: AsyncSession = Depends(get_db),
):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()

    stmt = select(User)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(User.email.ilike(like), User.display_name.ilike(like)))
    if type == "guest":
        stmt = stmt.where(User.is_guest.is_(True))
    elif type == "registered":
        stmt = stmt.where(User.is_guest.is_(False))
    elif type == "admin":
        stmt = stmt.where(User.is_admin.is_(True))

    users = (await db.scalars(stmt)).all()
    tag_counts = dict((await db.execute(select(Tag.user_id, func.count()).group_by(Tag.user_id))).all())
    fav_counts = dict(
        (await db.execute(select(Favorite.user_id, func.count()).group_by(Favorite.user_id))).all()
    )
    saved_counts = dict(
        (await db.execute(select(SavedArticle.user_id, func.count()).group_by(SavedArticle.user_id))).all()
    )
    rows = [
        {
            "user": u,
            "tags": tag_counts.get(u.id, 0),
            "favorites": fav_counts.get(u.id, 0),
            "saved": saved_counts.get(u.id, 0),
        }
        for u in users
    ]

    sort_key_fns = {
        "account": lambda r: (r["user"].email or r["user"].display_name or "").lower(),
        "type": lambda r: (r["user"].is_admin, not r["user"].is_guest),
        "tags": lambda r: r["tags"],
        "favorites": lambda r: r["favorites"],
        "saved": lambda r: r["saved"],
        "created_at": lambda r: r["user"].created_at,
    }
    rows.sort(key=sort_key_fns.get(sort, sort_key_fns["created_at"]), reverse=(dir == "desc"))

    sort_links = {col: _user_sort_href(q, type, col, sort, dir) for col in _USER_SORT_COLUMNS}

    return templates.TemplateResponse(
        request,
        "admin/users.html",
        {
            "show_nav": True,
            "rows": rows,
            "current_admin_id": admin.id,
            "q": q,
            "type": type,
            "sort": sort,
            "dir": dir,
            "sort_links": sort_links,
            "error": request.query_params.get("error"),
            "message": request.query_params.get("message"),
        },
    )


@router.post("/users/{user_id}/delete")
async def delete_user_ui(request: Request, user_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    if user_id == admin.id:
        return RedirectResponse(
            "/admin-ui/users?error=Nu îți poți șterge propriul cont din acest panou.", status_code=303
        )
    user = await db.get(User, user_id)
    if user:
        await db.delete(user)
        await db.commit()
    return RedirectResponse("/admin-ui/users?message=Cont șters.", status_code=303)


@router.get("/stats", response_class=HTMLResponse)
async def stats_ui(request: Request, db: AsyncSession = Depends(get_db)):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    total_clicks = await db.scalar(select(func.count()).select_from(ArticleClick)) or 0
    top_stmt = (
        select(
            Article.id,
            Article.title,
            Source.name.label("source_name"),
            func.count(ArticleClick.id).label("clicks"),
        )
        .join(ArticleClick, ArticleClick.article_id == Article.id)
        .join(Source, Source.id == Article.source_id)
        .group_by(Article.id, Article.title, Source.name)
        .order_by(func.count(ArticleClick.id).desc())
        .limit(30)
    )
    top_articles = [dict(row._mapping) for row in (await db.execute(top_stmt)).all()]
    per_source_stmt = (
        select(Source.name, func.count(ArticleClick.id).label("clicks"))
        .join(Article, Article.source_id == Source.id)
        .join(ArticleClick, ArticleClick.article_id == Article.id)
        .group_by(Source.name)
        .order_by(func.count(ArticleClick.id).desc())
    )
    per_source = [dict(row._mapping) for row in (await db.execute(per_source_stmt)).all()]
    return templates.TemplateResponse(
        request,
        "admin/stats.html",
        {
            "show_nav": True,
            "total_clicks": total_clicks,
            "top_articles": top_articles,
            "per_source": per_source,
            "frontend_url": settings.frontend_url,
        },
    )


@router.get("/scraping", response_class=HTMLResponse)
async def scraping_ui(request: Request, db: AsyncSession = Depends(get_db)):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    stmt = (
        select(
            ScrapeRun.id,
            ScrapeRun.source_id,
            ScrapeRun.started_at,
            ScrapeRun.status,
            ScrapeRun.items_found,
            ScrapeRun.items_new,
            ScrapeRun.items_failed,
            Source.name.label("source_name"),
        )
        .join(Source, Source.id == ScrapeRun.source_id)
        .where(Source.owner_user_id.is_(None))
        .order_by(ScrapeRun.started_at.desc())
        .limit(100)
    )
    runs = [dict(row._mapping) for row in (await db.execute(stmt)).all()]
    return templates.TemplateResponse(
        request,
        "admin/scraping.html",
        {"show_nav": True, "runs": runs, "message": request.query_params.get("message")},
    )


@router.post("/scraping/run-all")
async def run_all_ui(request: Request, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    admin = await _current_admin(request, db)
    if not admin:
        return _login_redirect()
    sources = (
        await db.scalars(select(Source).where(Source.owner_user_id.is_(None), Source.is_enabled.is_(True)))
    ).all()
    for source in sources:
        background_tasks.add_task(_scrape_new_source, source.id)
    return RedirectResponse(
        f"/admin-ui/scraping?message=Pornit scraping pentru {len(sources)} surse.", status_code=303
    )
