from datetime import timedelta

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.modules.accounts.models import Consent, Preferences, Profile
from app.modules.accounts.router import lock_account, preferences_payload, profile_payload, throttle
from app.modules.accounts.security import COOKIE, Actor, Db, now, verify_password
from app.modules.checkins.models import DailyLog
from app.modules.checkins.router import log_payload
from app.modules.cycles.models import Prediction
from app.modules.cycles.service import history_for, refresh_tracking
from app.modules.notifications.models import Job
from app.modules.periods.router import period_payload
from app.modules.privacy.models import AuditEvent
from app.modules.recommendations.models import Feedback

router = APIRouter(prefix="/api/v1/privacy", tags=["privacy"])


class Confirmation(BaseModel):
    password: str = Field(min_length=1, max_length=128)


def confirm(data: Confirmation, request: Request, db: Db, actor: Actor) -> None:
    user, session = actor
    throttle(request, db, "reauth", str(user.id))
    lock_account(db, user)
    db.refresh(user)
    if user.demo:
        matches = data.password == "DELETE DEMO"
    elif user.google_subject:
        if session.created_at + timedelta(minutes=15) <= now():
            raise HTTPException(403, "Sign in with Google again to confirm this action.")
        matches = data.password == "CONFIRM"
    else:
        matches = verify_password(user.password_hash, data.password)
    if not matches:
        raise HTTPException(403, "Confirmation did not match.")


def fields(row, keys: str) -> dict:
    return {key: getattr(row, key) for key in keys.split()}


def get_consents(db: Db, actor: Actor) -> list[dict]:
    rows = db.scalars(
        select(Consent)
        .where(Consent.user_id == actor[0].id)
        .order_by(
            Consent.created_at.desc(),
        )
    )
    return [fields(row, "purpose policy_version granted created_at") for row in rows]


@router.get("/consents")
def consents(actor: Actor, db: Db) -> list[dict]:
    return get_consents(db, actor)


@router.get("/export")
def export(actor: Actor, db: Db, response: Response) -> dict:
    user, session = actor
    if not user.demo and session.created_at + timedelta(minutes=15) <= now():
        raise HTTPException(403, "Sign in again before exporting your records.")
    lock_account(db, user)
    response.headers["Content-Disposition"] = 'attachment; filename="spot-on-export.json"'

    def owned(model):
        return db.scalars(select(model).where(model.user_id == user.id))

    payload = {
        "schema_version": "1",
        "exported_at": now(),
        "account": fields(user, "id email demo created_at verified_at"),
        "profile": profile_payload(db.get(Profile, user.id)),
        "preferences": preferences_payload(db.get(Preferences, user.id)),
        "consents": get_consents(db, actor),
        "periods": [period_payload(row) for row in history_for(db, user)],
        "checkins": [log_payload(row) for row in owned(DailyLog)],
        "predictions": [
            fields(
                row,
                "id anchor_start predicted_start window_start window_end "
                "history_count method uncertainty algorithm_version created_at "
                "superseded_at",
            )
            for row in owned(Prediction)
        ],
        "reminders": [
            fields(row, "id status offset_days scheduled_at attempts") for row in owned(Job)
        ],
        "feedback": [fields(row, "content_id helpful created_at") for row in owned(Feedback)],
    }
    db.add(AuditEvent(actor_user_id=user.id, event_type="export"))
    db.commit()
    return payload


@router.post("/revoke-tracking", status_code=204)
def revoke_tracking(data: Confirmation, actor: Actor, db: Db, request: Request) -> None:
    confirm(data, request, db, actor)
    user = actor[0]
    profile = db.get(Profile, user.id)
    if profile.adult_confirmed:
        profile.adult_confirmed = False
        db.add(Consent(user_id=user.id, purpose="tracking", granted=False))
    preferences = db.get(Preferences, user.id)
    if preferences.reminders_enabled:
        preferences.reminders_enabled = False
        db.add(Consent(user_id=user.id, purpose="reminders", granted=False))
    refresh_tracking(db, user)
    db.commit()


@router.delete("/account", status_code=204)
def delete_account(
    data: Confirmation,
    actor: Actor,
    db: Db,
    request: Request,
    response: Response,
) -> None:
    confirm(data, request, db, actor)
    db.delete(actor[0])
    db.add(AuditEvent(event_type="account_deleted"))
    db.commit()
    response.delete_cookie(COOKIE, path="/api")
