from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select

from app.modules.accounts.models import User
from app.modules.accounts.router import lock_account
from app.modules.accounts.security import Db, Tracker, local_date
from app.modules.cycles.service import refresh_tracking
from app.modules.periods.models import Period

router = APIRouter(prefix="/api/v1/periods", tags=["periods"])


class PeriodInput(BaseModel):
    start_date: date
    end_date: date | None = None
    end_unknown: bool = False
    history_gap: bool = False


class PeriodEdit(PeriodInput):
    revision: int = Field(ge=1)


def duration(period: Period) -> int | None:
    return (period.end_date - period.start_date).days + 1 if period.end_date else None


def period_payload(period: Period) -> dict:
    return {
        "id": period.id,
        "start_date": period.start_date,
        "end_date": period.end_date,
        "end_unknown": period.end_unknown,
        "history_gap": period.history_gap,
        "duration": duration(period),
        "revision": period.revision,
    }


def owned_period(period_id: UUID, user: User, db: Db) -> Period:
    period = db.scalar(select(Period).where(Period.id == period_id, Period.user_id == user.id))
    if period is None:
        raise HTTPException(404)
    return period


def validate_range(data: PeriodInput, user: User, db: Db, editing: UUID | None = None) -> None:
    today = local_date(db, user)
    if data.start_date > today or (data.end_date and data.end_date > today):
        raise HTTPException(400, "Recorded dates cannot be in the future.")
    if data.end_date and data.end_date < data.start_date:
        raise HTTPException(400, "End date must be on or after the start date.")
    if data.end_unknown and data.end_date:
        raise HTTPException(400, "Choose either an end date or an unknown end.")
    if data.end_unknown and data.start_date == today:
        raise HTTPException(400, "Use an open period for bleeding that started today.")
    query = select(Period.id).where(
        Period.user_id == user.id,
        Period.id != editing,
        reaches_date(data.start_date),
    )
    recorded_end = data.start_date if data.end_unknown else data.end_date
    if recorded_end:
        query = query.where(Period.start_date <= recorded_end)
    if db.scalar(query.limit(1)) is not None:
        raise HTTPException(409, "These dates overlap a period. Check for an open episode.")


def reaches_date(day: date):
    return or_(
        and_(Period.end_date.is_(None), ~Period.end_unknown),
        func.coalesce(Period.end_date, Period.start_date) >= day,
    )


@router.get("")
def list_periods(
    user: Tracker,
    db: Db,
    start: date | None = None,
    end: date | None = None,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0, le=10000),
) -> dict:
    if start and end and end < start:
        raise HTTPException(400, "Choose a valid date range.")
    query = select(Period).where(Period.user_id == user.id)
    if start:
        query = query.where(reaches_date(start))
    if end:
        query = query.where(Period.start_date <= end)
    rows = list(
        db.scalars(query.order_by(Period.start_date.desc()).offset(offset).limit(limit + 1))
    )
    return {
        "items": [period_payload(period) for period in rows[:limit]],
        "next_offset": offset + limit if len(rows) > limit else None,
    }


@router.post("", status_code=201)
def add_period(data: PeriodInput, user: Tracker, db: Db) -> dict:
    lock_account(db, user)
    validate_range(data, user, db)
    period = Period(user_id=user.id, **data.model_dump())
    db.add(period)
    refresh_tracking(db, user)
    db.commit()
    return period_payload(period)


@router.get("/{period_id}")
def get_period(period_id: UUID, user: Tracker, db: Db) -> dict:
    return period_payload(owned_period(period_id, user, db))


@router.patch("/{period_id}")
def edit_period(period_id: UUID, data: PeriodEdit, user: Tracker, db: Db) -> dict:
    lock_account(db, user)
    period = owned_period(period_id, user, db)
    if data.revision != period.revision:
        raise HTTPException(409, "This episode changed. Reload before editing.")
    validate_range(data, user, db, period.id)
    for key, value in data.model_dump(exclude={"revision"}).items():
        setattr(period, key, value)
    period.revision += 1
    refresh_tracking(db, user)
    db.commit()
    return period_payload(period)


@router.delete("/{period_id}", status_code=204)
def remove_period(
    period_id: UUID,
    user: Tracker,
    db: Db,
    if_match: Annotated[str | None, Header()] = None,
) -> None:
    lock_account(db, user)
    period = owned_period(period_id, user, db)
    if if_match is not None and if_match.strip('"') != str(period.revision):
        raise HTTPException(409, "This episode changed. Reload before deleting.")
    db.delete(period)
    refresh_tracking(db, user)
    db.commit()
