from fastapi import APIRouter, Query

from app.modules.accounts.security import Db, Tracker
from app.modules.cycles.service import analysis_for, cycle_view, history_for, history_view

router = APIRouter(prefix="/api/v1/cycles", tags=["cycles"])


@router.get("/current")
def current(user: Tracker, db: Db) -> dict:
    return cycle_view(db, user)


@router.get("/prediction")
def prediction(user: Tracker, db: Db) -> dict:
    return cycle_view(db, user)["prediction"]


@router.get("/history")
def history(
    user: Tracker,
    db: Db,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0, le=10000),
) -> dict:
    rows = list(reversed(history_view(history_for(db, user))))
    return {
        "items": rows[offset : offset + limit],
        "next_offset": offset + limit if len(rows) > offset + limit else None,
    }


@router.get("/analysis")
def analysis(user: Tracker, db: Db) -> dict:
    return analysis_for(db, user)
