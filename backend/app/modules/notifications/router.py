from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.modules.accounts.models import AuthToken, Consent, Preferences, User
from app.modules.accounts.router import throttle
from app.modules.accounts.schemas import TokenInput
from app.modules.accounts.security import Db, check_origin, digest, now
from app.modules.cycles.service import refresh_tracking

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.post("/unsubscribe", dependencies=[Depends(check_origin)])
def unsubscribe(data: TokenInput, request: Request, db: Db) -> dict:
    throttle(request, db, "unsubscribe")
    hashed = digest(data.token)
    user_id = db.scalar(
        select(AuthToken.user_id).where(
            AuthToken.token_hash == hashed,
            AuthToken.purpose == "unsubscribe",
        )
    )
    user = db.scalar(select(User).where(User.id == user_id).with_for_update()) if user_id else None
    if user:
        record = db.scalar(
            select(AuthToken).where(AuthToken.token_hash == hashed).with_for_update()
        )
        if record and not record.used_at and record.expires_at > now():
            record.used_at = now()
            prefs = db.get(Preferences, user.id)
            if prefs.reminders_enabled:
                prefs.reminders_enabled = False
                db.add(Consent(user_id=user.id, purpose="reminders", granted=False))
                refresh_tracking(db, user)
            db.commit()
    return {"message": "If the link was active, email reminders are turned off."}
