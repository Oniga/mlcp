from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_optional_user
from app.db.session import get_db
from app.models.feedback import Feedback
from app.models.user import User
from app.schemas.feedback import FeedbackCreateIn, FeedbackCreateOut

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post("", response_model=FeedbackCreateOut, status_code=201)
async def submit_feedback(
    body: FeedbackCreateIn,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> FeedbackCreateOut:
    """Public — works fully anonymously (no session at all) as well as for
    guest or registered users; user_id stays NULL when there's no session."""
    title = body.title.strip()
    suggestion = body.suggestion.strip()
    if not title or not suggestion:
        raise HTTPException(status_code=422, detail="Titlul și mesajul sunt obligatorii.")
    feedback = Feedback(user_id=user.id if user else None, title=title[:200], suggestion=suggestion, status="new")
    db.add(feedback)
    await db.commit()
    return FeedbackCreateOut(id=feedback.id)
