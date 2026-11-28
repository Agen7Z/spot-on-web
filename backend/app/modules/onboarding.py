from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.modules.accounts.models import Consent, Preferences, Profile
from app.modules.accounts.router import lock_account, session_payload
from app.modules.accounts.schemas import ProfileInput
from app.modules.accounts.security import Actor, Db
from app.modules.cycles.service import refresh_tracking
from app.modules.periods.models import Period
from app.modules.periods.router import PeriodInput, validate_range

router = APIRouter(prefix="/api/v1/users/me", tags=["settings"])


class OnboardingInput(BaseModel):
    profile: ProfileInput
    usual_cycle_days: int | None = Field(default=None, ge=15, le=120)
    reminders_enabled: bool = False
    first_period: PeriodInput | None = None
    previous_periods: list[PeriodInput] = Field(default_factory=list, max_length=3)


@router.post("/onboarding")
def onboard(data: OnboardingInput, actor: Actor, db: Db) -> dict:
    user, session = actor
    lock_account(db, user)
    profile, preferences = db.get(Profile, user.id), db.get(Preferences, user.id)
    if profile.adult_confirmed:
        raise HTTPException(409, "Your journal is already set up. Use Settings to make changes.")
    for key, value in data.profile.model_dump(exclude={"tracking_consent"}).items():
        setattr(profile, key, value)
    preferences.usual_cycle_days = data.usual_cycle_days
    db.add(Consent(user_id=user.id, purpose="tracking", granted=True))
    if preferences.reminders_enabled != data.reminders_enabled:
        preferences.reminders_enabled = data.reminders_enabled
        db.add(Consent(user_id=user.id, purpose="reminders", granted=data.reminders_enabled))
    if data.first_period and data.previous_periods:
        raise HTTPException(400, "Use one format to submit earlier periods.")
    periods = [data.first_period] if data.first_period else data.previous_periods
    for episode in sorted(periods, key=lambda item: item.start_date):
        validate_range(episode, user, db)
        db.add(Period(user_id=user.id, **episode.model_dump()))
    refresh_tracking(db, user)
    db.commit()
    return session_payload(db, user, session)
