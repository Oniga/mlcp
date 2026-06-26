import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.article import Article
from app.models.article_click import ArticleClick

router = APIRouter(tags=["clicks"])


@router.get("/go/{article_id}")
async def go_to_source(article_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> RedirectResponse:
    """Public, unauthenticated redirect used by the 'read on source' button —
    logs the click before sending the reader on to the original article."""
    article = await db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    db.add(ArticleClick(article_id=article.id))
    await db.commit()
    return RedirectResponse(article.url, status_code=302)
