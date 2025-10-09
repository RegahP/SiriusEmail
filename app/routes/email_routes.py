from __future__ import annotations
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.models import User
from app.utils import get_db
from app.services.email_service import get_email_service, EmailService
from app.providers.base import OutgoingEmail, ProviderError
from app.settings import get_settings

router = APIRouter(prefix="/email", tags=["email"])
settings = get_settings()

# --------- Schemas ---------
class SendEmailRequest(BaseModel):
    to: EmailStr
    subject: str = Field(..., min_length=1, max_length=200)
    body: str = Field(..., min_length=1)
    from_email: Optional[EmailStr] = None

class SendEmailResponse(BaseModel):
    message: str = "sent"

# --------- Helpers ---------
def _reset_quota_if_new_day(user: User) -> None:
    today = date.today()
    if user.last_reset_date != today:
        user.emails_sent_today = 0
        user.last_reset_date = today

# --------- Routes ---------
@router.post("/send", response_model=SendEmailResponse, status_code=status.HTTP_200_OK)
async def send_email(
    payload: SendEmailRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
):
    # Reset quota if a new day started
    _reset_quota_if_new_day(current_user)

    db.add(current_user)
    db.commit()
    db.refresh(current_user)

    # Enforce per-user daily quota
    if current_user.emails_sent_today >= settings.EMAIL_QUOTA_PER_DAY:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily email quota exceeded ({settings.EMAIL_QUOTA_PER_DAY}/day).",
        )

    # Build outgoing email
    outgoing = OutgoingEmail(
        to=payload.to,
        subject=payload.subject,
        body=payload.body,
        from_email=payload.from_email,
    )

    # Try to send with failover
    try:
        await email_service.send_email(outgoing)
    except ProviderError as ex:
        # Map provider failure to HTTP
        # If provider said it's retriable, surface a 502 (Bad Gateway)
        # Else (non-retriable like bad creds/domain), surface 400 or the provider code if present
        status_code = ex.status_code or (502 if ex.retriable else 400)
        raise HTTPException(status_code=status_code, detail=str(ex)) from ex

    # Success → increment quota counter and persist
    current_user.emails_sent_today += 1
    db.add(current_user)
    db.commit()

    return SendEmailResponse(message="sent")