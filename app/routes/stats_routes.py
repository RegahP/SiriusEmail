from __future__ import annotations
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.models import User
from app.utils import get_db

router = APIRouter(prefix="/stats", tags=["stats"])

class UserStat(BaseModel):
    username: str
    emails_sent_today: int

class StatsResponse(BaseModel):
    users: List[UserStat]

@router.get("", response_model=StatsResponse)
def get_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")

    rows = (
        db.query(User.username, User.emails_sent_today)
        .filter(User.emails_sent_today > 0)
        .order_by(User.emails_sent_today.desc(), User.username.asc())
        .all()
    )

    return StatsResponse(
        users=[UserStat(username=u, emails_sent_today=cnt) for (u, cnt) in rows]
    )