from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select

from app.modules.accounts.models import User
from app.modules.accounts.router import lock_account
from app.modules.accounts.security import Db, Tracker, local_date
from app.modules.checkins.models import DailyLog, Symptom, SymptomEntry
from app.safety.screening import SafetyFlag, screen

router = APIRouter(prefix="/api/v1", tags=["check-ins"])


class SymptomInput(BaseModel):
    slug: str = Field(min_length=1, max_length=30)
    severity: int = Field(ge=1, le=10)
    duration_hours: int | None = Field(default=None, ge=1, le=8760)
    qualifiers: list[Literal["sudden", "worsening", "recurring", "disruptive"]] = Field(
        default_factory=list,
        max_length=4,
    )


class DailyInput(BaseModel):
    revision: int | None = Field(default=None, ge=1)
    flow: Literal["none", "spotting", "light", "medium", "heavy"] | None = None
    mood: Literal["steady", "low", "anxious", "irritable", "positive"] | None = None
    sleep_hours: float | None = Field(default=None, ge=0, le=24)
    notes: str | None = Field(default=None, max_length=2000)
    no_symptoms: bool = False
    symptoms: list[SymptomInput] = Field(default_factory=list, max_length=14)
    safety_flags: list[SafetyFlag] = Field(default_factory=list, max_length=7)

    @model_validator(mode="after")
    def validate_symptoms(self):
        if len({item.slug for item in self.symptoms}) != len(self.symptoms):
            raise ValueError("Choose each symptom once.")
        if self.no_symptoms and (self.symptoms or self.safety_flags):
            raise ValueError("Remove reported symptoms before marking none.")
        return self


def get_log(db: Db, user: User, day: date) -> DailyLog | None:
    return db.scalar(
        select(DailyLog).where(DailyLog.user_id == user.id, DailyLog.local_date == day)
    )


def log_safety(log: DailyLog | None) -> dict | None:
    if not log:
        return None
    flags = list(log.safety_flags)
    for item in log.symptoms:
        if set(item.qualifiers) & {"worsening", "recurring", "disruptive"}:
            flags.append("persistent_or_disruptive")
        if (
            item.symptom.slug in {"pelvic-pain", "cramps"}
            and item.severity >= 8
            and "sudden" in item.qualifiers
        ):
            flags.append("sudden_severe_pain")
    return screen(flags, max((item.severity for item in log.symptoms), default=0))


def log_payload(log: DailyLog) -> dict:
    return {
        **{
            key: getattr(log, key)
            for key in (
                "local_date",
                "revision",
                "flow",
                "mood",
                "sleep_hours",
                "notes",
                "no_symptoms",
                "safety_flags",
            )
        },
        "symptoms": [
            {
                "slug": item.symptom.slug,
                "severity": item.severity,
                "duration_hours": item.duration_hours,
                "qualifiers": item.qualifiers,
            }
            for item in sorted(log.symptoms, key=lambda item: item.symptom.slug)
        ],
        "safety": log_safety(log),
    }


@router.get("/symptoms")
def catalog(user: Tracker, db: Db) -> list[dict]:
    return [
        {"slug": item.slug, "name": item.display_name}
        for item in db.scalars(
            select(Symptom).where(Symptom.active).order_by(Symptom.display_name),
        )
    ]


@router.get("/daily-logs")
def list_logs(
    user: Tracker,
    db: Db,
    start: date | None = None,
    end: date | None = None,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0, le=10000),
) -> dict:
    if start and end and end < start:
        raise HTTPException(400, "Choose a valid date range.")
    query = select(DailyLog).where(DailyLog.user_id == user.id)
    if start:
        query = query.where(DailyLog.local_date >= start)
    if end:
        query = query.where(DailyLog.local_date <= end)
    rows = list(
        db.scalars(query.order_by(DailyLog.local_date.desc()).offset(offset).limit(limit + 1))
    )
    return {
        "items": [log_payload(log) for log in rows[:limit]],
        "next_offset": offset + limit if len(rows) > limit else None,
    }


@router.get("/daily-logs/{day}")
def read_log(day: date, user: Tracker, db: Db) -> dict:
    log = get_log(db, user, day)
    if log is None:
        raise HTTPException(404)
    return log_payload(log)


@router.put("/daily-logs/{day}")
def save_log(day: date, data: DailyInput, user: Tracker, db: Db) -> dict:
    lock_account(db, user)
    if day > local_date(db, user):
        raise HTTPException(400, "Check-in dates cannot be in the future.")
    catalog = {
        item.slug: item
        for item in db.scalars(
            select(Symptom).where(
                Symptom.active.is_(True),
                Symptom.slug.in_([item.slug for item in data.symptoms]),
            )
        )
    }
    if len(catalog) != len(data.symptoms):
        raise HTTPException(400, "A selected symptom is unavailable.")
    log = get_log(db, user, day)
    if data.revision is not None and (log is None or log.revision != data.revision):
        raise HTTPException(409, "This check-in changed. Reload before editing.")
    if log is None:
        log = DailyLog(user_id=user.id, local_date=day)
        db.add(log)
    else:
        log.revision += 1
    for key, value in data.model_dump(exclude={"symptoms", "revision"}).items():
        setattr(log, key, value)
    entries = {item.symptom.slug: item for item in log.symptoms}
    new_entries = []
    for symptom in data.symptoms:
        entry = entries.get(symptom.slug) or SymptomEntry(symptom=catalog[symptom.slug])
        entry.severity = symptom.severity
        entry.duration_hours = symptom.duration_hours
        entry.qualifiers = symptom.qualifiers
        new_entries.append(entry)
    log.symptoms = new_entries
    db.commit()
    return log_payload(log)


@router.delete("/daily-logs/{day}", status_code=204)
def delete_log(day: date, user: Tracker, db: Db) -> None:
    lock_account(db, user)
    log = get_log(db, user, day)
    if log is None:
        raise HTTPException(404)
    db.delete(log)
    db.commit()
