from bisect import bisect_right
from dataclasses import asdict
from statistics import mean, median

from sqlalchemy import select

from app.algorithms.phase import estimate_phase
from app.algorithms.prediction import VERSION, Forecast, forecast, summarize
from app.modules.accounts.models import Preferences, Profile, User
from app.modules.accounts.security import Db, digest, local_date, now
from app.modules.cycles.models import Prediction
from app.modules.notifications.scheduling import sync_jobs
from app.modules.periods.models import Period


def history_for(db: Db, user: User) -> list[Period]:
    return list(
        db.scalars(
            select(Period)
            .where(
                Period.user_id == user.id,
            )
            .order_by(Period.start_date)
        )
    )


def history_inputs(db: Db, user: User, periods: list[Period]) -> tuple[Forecast, str]:
    profile = db.get(Profile, user.id)
    preferences = db.get(Preferences, user.id)
    recent = periods[-7:]
    starts = [period.start_date for period in recent]
    gaps = frozenset(period.start_date for period in recent if period.history_gap)
    unsuitable = profile.tracking_only or bool(profile.cycle_context) or not profile.adult_confirmed
    usual = preferences.usual_cycle_days if len(starts) <= 1 else None
    signature = digest(repr((VERSION, starts, sorted(gaps), unsuitable, usual)))
    return forecast(starts, usual, unsuitable=unsuitable, gaps=gaps), signature


def recompute(db: Db, user: User) -> Prediction:
    db.flush()
    periods = history_for(db, user)
    estimate, revision = history_inputs(db, user, periods)
    existing = db.scalar(
        select(Prediction).where(
            Prediction.user_id == user.id,
            Prediction.superseded_at.is_(None),
        )
    )
    if existing and existing.input_revision == revision:
        return existing
    if existing:
        existing.superseded_at = now()
        db.flush()
    anchor = periods[-1] if periods else None
    fields = asdict(estimate)
    del fields["is_clinically_validated"]
    current = Prediction(
        user_id=user.id,
        anchor_period_id=anchor.id if anchor else None,
        anchor_start=anchor.start_date if anchor else None,
        input_revision=revision,
        **fields,
    )
    db.add(current)
    db.flush()
    return current


def cycle_view(db: Db, user: User) -> dict:
    today = local_date(db, user)
    periods = history_for(db, user)
    estimate, _ = history_inputs(db, user, periods)
    latest = periods[-1] if periods else None
    bleeding = bool(
        latest
        and latest.start_date <= today
        and (
            latest.start_date == today
            if latest.end_unknown
            else latest.end_date is None or latest.end_date >= today
        )
    )
    return {
        "local_date": today,
        "prediction": {
            **asdict(estimate),
            "overdue": bool(estimate.window_end and today > estimate.window_end),
        },
        "phase": estimate_phase(
            today, estimate, bleeding=bleeding, anchor=latest.start_date if latest else None
        ),
    }


def refresh_tracking(db: Db, user: User) -> Prediction:
    prediction = recompute(db, user)
    sync_jobs(db, user, prediction)
    return prediction


def history_view(periods: list[Period]) -> list[dict]:
    result = []
    previous = None
    for period in periods:
        result.append(
            {
                "start_date": period.start_date,
                "duration": (period.end_date - period.start_date).days + 1
                if period.end_date
                else None,
                "length": (period.start_date - previous).days if previous else None,
                "history_gap": period.history_gap,
                "end_unknown": period.end_unknown,
            }
        )
        previous = period.start_date
    return result


def pattern_observations(history: list[dict], prediction: dict) -> list[dict]:
    observations = []
    valid = [
        row["length"] for row in history if row["length"] is not None and not row["history_gap"]
    ]
    if any(row["history_gap"] for row in history):
        observations.append(("history_gap", "A gap is marked in your history."))
    if len(valid) >= 2 and max(valid[-6:]) - min(valid[-6:]) > 9:
        observations.append(
            ("variable", "Your recent recorded intervals vary by more than nine days.")
        )
    if len(valid) >= 4 and abs(valid[-1] - median(valid[-4:-1])) >= 7:
        observations.append(
            ("baseline_change", "Your last recorded interval differs from your recent baseline.")
        )
    if prediction["overdue"]:
        observations.append(
            ("past_window", "The estimated window has passed. Check whether a start is missing.")
        )
    return [
        {"type": "pattern_observation", "code": code, "message": message}
        for code, message in observations
    ]


def accuracy_for(db: Db, user: User, periods: list[Period]) -> dict | None:
    snapshots = db.scalars(
        select(Prediction)
        .where(
            Prediction.user_id == user.id,
            Prediction.predicted_start.is_not(None),
        )
        .order_by(Prediction.created_at.desc())
    )
    starts = [period.start_date for period in periods]
    errors, hits, widths = [], [], []
    measured = set()
    for item in snapshots:
        anchor = item.anchor_start
        if anchor is None or anchor not in starts or anchor in measured:
            continue
        index = bisect_right(starts, anchor)
        if index >= len(starts) or periods[index].history_gap:
            continue
        actual = starts[index]
        if item.created_at.date() >= actual:
            continue
        measured.add(anchor)
        errors.append(abs((item.predicted_start - actual).days))
        hits.append(item.window_start <= actual <= item.window_end)
        widths.append((item.window_end - item.window_start).days + 1)
    if len(errors) < 3:
        return None
    return {
        "count": len(errors),
        "mae": mean(errors),
        "median_absolute_error": median(errors),
        "window_coverage": mean(hits),
        "mean_width": mean(widths),
    }


def analysis_for(db: Db, user: User) -> dict:
    periods = history_for(db, user)
    rows = history_view(periods)
    prediction = cycle_view(db, user)["prediction"]
    return {
        "lengths": summarize(
            [r["length"] for r in rows if r["length"] is not None and not r["history_gap"]]
        ),
        "durations": summarize([r["duration"] for r in rows if r["duration"] is not None]),
        "observations": pattern_observations(rows, prediction),
        "missing_history_count": sum(row["history_gap"] for row in rows),
        "accuracy": accuracy_for(db, user, periods),
    }
