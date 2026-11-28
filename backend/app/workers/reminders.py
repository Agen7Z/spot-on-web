from argparse import ArgumentParser
from datetime import UTC, datetime, timedelta
from random import uniform
from secrets import token_urlsafe
from time import sleep
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.session import make_engine
from app.modules.accounts.models import AuthToken, Mail, Preferences, Profile, User
from app.modules.accounts.security import digest, now
from app.modules.cycles.models import Prediction
from app.modules.notifications.models import Job
from app.modules.notifications.scheduling import cancel, valid_prediction, wall_time_utc

MAX_ATTEMPTS = 4
LEASE = timedelta(minutes=2)
FRESHNESS = timedelta(hours=4)


class TransientDeliveryError(Exception):
    pass


class PermanentDeliveryError(Exception):
    pass


class UnknownDeliveryError(Exception):
    pass


def claim(factory: sessionmaker[Session], instant: datetime) -> tuple[UUID, UUID, UUID] | None:
    with factory.begin() as db:
        job = db.scalar(
            select(Job)
            .where(
                or_(
                    and_(Job.status == "pending", Job.next_attempt_at <= instant),
                    and_(Job.status == "processing", Job.lease_until <= instant),
                )
            )
            .order_by(Job.next_attempt_at, Job.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if not job:
            return None
        # This adapter stores acceptance atomically with the fake message. An expired lease is safe
        # to reclaim. A future external adapter needs reconciliation before reusing expired leases.
        job.status = "processing"
        job.lease_until = instant + LEASE
        job.lease_id = uuid4()
        return job.user_id, job.id, job.lease_id


def fake_send(db: Session, job: Job, prediction: Prediction, instant: datetime) -> str:
    existing = db.scalar(select(Mail.id).where(Mail.idempotency_key == job.idempotency_key))
    if existing:
        return str(existing)
    token = token_urlsafe(32)
    db.add(
        AuthToken(
            user_id=job.user_id,
            token_hash=digest(token),
            purpose="unsubscribe",
            expires_at=instant + timedelta(days=30),
        )
    )
    text = "You have a new reminder. Sign in to Spot-On to view it."
    if db.get(Preferences, job.user_id).email_detail_opt_in:
        text += f" Estimated period window: {prediction.window_start} to {prediction.window_end}."
    text += f"\n\nTurn off reminders: /unsubscribe#token={token}"
    mail = Mail(
        user_id=job.user_id,
        purpose="reminder",
        subject="Your Spot-On reminder",
        body=text,
        idempotency_key=job.idempotency_key,
    )
    db.add(mail)
    db.flush()
    return str(mail.id)


def process(factory, claimed, instant: datetime, send=fake_send) -> None:
    user_id, job_id, lease_id = claimed
    with factory.begin() as db:
        user = db.scalar(select(User).where(User.id == user_id).with_for_update())
        if not user:
            return
        job = db.scalar(
            select(Job).where(Job.id == job_id, Job.user_id == user_id).with_for_update()
        )
        if not job or job.status != "processing" or job.lease_id != lease_id:
            return
        prediction = db.get(Prediction, job.prediction_id)
        prefs = db.get(Preferences, user_id)
        zone = ZoneInfo(db.get(Profile, user_id).timezone)
        if (
            not prediction
            or not valid_prediction(db, user, prediction)
            or job.offset_days not in prefs.reminder_offsets
            or instant - job.scheduled_at > FRESHNESS
            or instant.astimezone(zone).date() >= prediction.predicted_start
            or job.scheduled_at
            != wall_time_utc(
                prediction.predicted_start - timedelta(days=job.offset_days),
                prefs.local_send_time,
                zone,
            )
        ):
            cancel(job)
            return
        job.attempts += 1
        job.lease_until = job.lease_id = None
        try:
            with db.begin_nested():
                job.provider_message_id = send(db, job, prediction, instant)
        except TransientDeliveryError:
            job.status = "pending" if job.attempts < MAX_ATTEMPTS else "failed"
            job.next_attempt_at = instant + timedelta(seconds=30 * 2**job.attempts + uniform(0, 15))
            job.last_error_code = "transient"
        except PermanentDeliveryError:
            job.status, job.last_error_code = "failed", "permanent"
        except UnknownDeliveryError:
            job.status, job.last_error_code = "unknown", "ambiguous"
        else:
            job.status, job.last_error_code = "accepted", None


def run_due(factory, instant: datetime, batch_size=100) -> int:
    n = 0
    while n < batch_size and (claimed := claim(factory, instant)):
        process(factory, claimed, instant)
        n += 1
    return n


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("--once", action="store_true", help="Process one batch and exit")
    parser.add_argument("--at", type=datetime.fromisoformat, help="Clock for a synthetic batch")
    args = parser.parse_args()
    settings = get_settings()
    if args.at and (settings.environment == "production" or not args.once or not args.at.tzinfo):
        parser.error("--at requires an offset-aware timestamp, --once, and local mode")
    engine = make_engine(settings)
    if engine is None:
        parser.error("Set SPOT_ON_DATABASE_URL before starting the worker")
    factory = sessionmaker(bind=engine)
    try:
        while True:
            try:
                run_due(factory, args.at.astimezone(UTC) if args.at else now())
            except SQLAlchemyError:
                if args.once:
                    parser.exit(1, "Database unavailable\n")
                print("reminder_database_unavailable", flush=True)
            if args.once:
                return
            sleep(15)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
