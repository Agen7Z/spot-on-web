from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.modules.accounts.models import Preferences, Profile, User
from app.modules.accounts.security import Db, digest, now
from app.modules.cycles.models import Prediction
from app.modules.notifications.models import Job
from app.modules.periods.models import Period


def wall_time_utc(day: date, send_time: time, zone: ZoneInfo) -> datetime:
    # Use the earlier occurrence of an ambiguous wall time. Advance through nonexistent times.
    wall_time = datetime.combine(day, send_time)
    for minutes in range(24 * 60 + 1):
        candidate = wall_time + timedelta(minutes=minutes)
        instant = candidate.replace(tzinfo=zone, fold=0).astimezone(UTC)
        if instant.astimezone(zone).replace(tzinfo=None) == candidate:
            return instant
    raise ValueError("No local time could be scheduled.")


def valid_prediction(db: Db, user: User, prediction: Prediction) -> bool:
    profile = db.get(Profile, user.id)
    prefs = db.get(Preferences, user.id)
    anchor = db.get(Period, prediction.anchor_period_id) if prediction.anchor_period_id else None
    return bool(
        user.verified_at
        and profile.adult_confirmed
        and not profile.tracking_only
        and not profile.cycle_context
        and prefs.reminders_enabled
        and anchor
        and (anchor.end_date or anchor.end_unknown)
        and not prediction.superseded_at
        and prediction.predicted_start
        and prediction.uncertainty in {"estimated", "limited_history"}
    )


def cancel(job: Job) -> None:
    job.status = "cancelled"
    job.lease_until = None
    job.lease_id = None


def sync_jobs(db: Db, user: User, prediction: Prediction, instant: datetime | None = None) -> None:
    db.flush()
    reference = instant or now()
    jobs = list(
        db.scalars(
            select(Job).where(
                Job.user_id == user.id,
                (Job.status.in_(["pending", "processing"])) | (Job.prediction_id == prediction.id),
            )
        )
    )
    by_key = {job.idempotency_key: job for job in jobs}
    desired = set()
    if valid_prediction(db, user, prediction):
        prefs = db.get(Preferences, user.id)
        zone = ZoneInfo(db.get(Profile, user.id).timezone)
        for offset in prefs.reminder_offsets:
            send_at = wall_time_utc(
                prediction.predicted_start - timedelta(days=offset), prefs.local_send_time, zone
            )
            key = digest(f"{user.id}:{prediction.id}:{offset}:email")
            job = by_key.get(key)
            if send_at <= reference:
                if job and job.scheduled_at == send_at:
                    desired.add(key)
                continue
            desired.add(key)
            if job is None:
                db.add(
                    Job(
                        user_id=user.id,
                        prediction_id=prediction.id,
                        scheduled_at=send_at,
                        next_attempt_at=send_at,
                        offset_days=offset,
                        idempotency_key=key,
                    )
                )
            elif job.status in {"cancelled", "pending", "processing"} and (
                job.status == "cancelled" or job.scheduled_at != send_at
            ):
                cancel(job)
                job.status = "pending"
                job.scheduled_at = job.next_attempt_at = send_at
                job.attempts = 0
    for job in jobs:
        if job.status in {"pending", "processing"} and job.idempotency_key not in desired:
            cancel(job)
