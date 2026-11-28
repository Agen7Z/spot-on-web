from datetime import timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, select

from app.modules.accounts.models import Consent, Preferences, Profile, User
from app.modules.accounts.router import new_user, session_payload, throttle
from app.modules.accounts.security import (
    Db,
    Tracker,
    check_origin,
    create_session,
    dummy_hash,
    local_date,
)
from app.modules.checkins.models import DailyLog, Symptom, SymptomEntry
from app.modules.checkins.router import get_log, log_payload
from app.modules.cycles.service import analysis_for, cycle_view, refresh_tracking
from app.modules.periods.models import Period
from app.modules.recommendations.router import recommendations_for

router = APIRouter(prefix="/api/v1", tags=["dashboard"])


@router.get("/dashboard")
def dashboard(user: Tracker, db: Db, request: Request) -> dict:
    view = cycle_view(db, user)
    log = get_log(db, user, view["local_date"])
    return {
        **view,
        "checkin": log_payload(log) if log else None,
        "care": recommendations_for(
            db, user, request.app.state.settings.environment == "production"
        ),
    }


@router.get("/insights")
def insights(user: Tracker, db: Db) -> dict:
    rows = db.execute(
        select(Symptom.display_name, func.count(SymptomEntry.symptom_id))
        .join(
            SymptomEntry,
            SymptomEntry.symptom_id == Symptom.id,
        )
        .join(DailyLog, DailyLog.id == SymptomEntry.daily_log_id)
        .where(
            DailyLog.user_id == user.id,
        )
        .group_by(Symptom.display_name)
        .order_by(func.count(SymptomEntry.symptom_id).desc(), Symptom.display_name)
    )
    return {
        **analysis_for(db, user),
        "symptoms": [{"name": name, "count": count} for name, count in rows],
    }


def seed_demo(db: Db, user: User) -> None:
    db.flush()
    profile = db.get(Profile, user.id)
    profile.display_name = "Demo"
    profile.adult_confirmed = True
    db.get(Preferences, user.id).usual_cycle_days = 28
    db.add(Consent(user_id=user.id, purpose="tracking", granted=True))
    today = local_date(db, user)
    day = today - timedelta(days=18)
    for step in [0, 29, 28, 30, 27, 30, 28]:
        day -= timedelta(days=step)
        db.add(Period(user_id=user.id, start_date=day, end_date=day + timedelta(days=4)))
    symptoms = dict(db.execute(select(Symptom.slug, Symptom.id)).all())
    previous_log = DailyLog(user_id=user.id, local_date=today - timedelta(days=2), flow="spotting")
    previous_log.symptoms = [SymptomEntry(symptom_id=symptoms["cramps"], severity=3)]
    db.add(previous_log)
    refresh_tracking(db, user)


@router.post("/auth/demo", dependencies=[Depends(check_origin)])
def demo(request: Request, response: Response, db: Db) -> dict:
    if not request.app.state.settings.local_mode:
        raise HTTPException(404)
    throttle(request, db, "demo", limit=20)
    user = new_user(db, f"demo-{uuid4().hex[:12]}@example.com", dummy_hash(), demo=True)
    seed_demo(db, user)
    session = create_session(request, response, db, user)
    return session_payload(db, user, session)
