import uuid
from datetime import datetime

from pydantic import BaseModel


class FeedbackCreateIn(BaseModel):
    title: str
    suggestion: str


class FeedbackCreateOut(BaseModel):
    id: uuid.UUID


class FeedbackOut(BaseModel):
    id: uuid.UUID
    title: str
    suggestion: str
    status: str
    created_at: datetime
    submitted_by: str
