from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.modules.accounts.models import Mail, User
from app.modules.notifications.models import Job
from app.modules.notifications.scheduling import wall_time_utc
from app.workers.reminders import (
    TransientDeliveryError,
    UnknownDeliveryError,
    claim,
    process,
    run_due,
)


def test_dst_resolution():
    zone = ZoneInfo("America/New_York")
    assert wall_time_utc(date(2024, 3, 10), time(2, 30), zone) == datetime(
        2024,
        3,
        10,
        7,
        tzinfo=UTC,
    )
    assert wall_time_utc(date(2024, 11, 3), time(1, 30), zone) == datetime(
        2024,
        11,
        3,
        5,
        30,
        tzinfo=UTC,
    )
    assert wall_time_utc(date(2026, 1, 1), time(9), ZoneInfo("Asia/Kathmandu")) == datetime(
        2026,
        1,
        1,
        3,
        15,
        tzinfo=UTC,
    )


def schedule(client, signup, store):
    credentials, headers = signup()
    today = date.fromisoformat(client.get("/api/v1/cycles/current").json()["local_date"])
    first = today - timedelta(days=15)
    response = client.post(
        "/api/v1/periods",
        headers=headers,
        json={
            "start_date": first.isoformat(),
            "end_date": (first + timedelta(days=3)).isoformat(),
        },
    )
    assert response.status_code == 201
    response = client.patch(
        "/api/v1/notifications/settings",
        headers=headers,
        json={
            "reminders_enabled": True,
            "usual_cycle_days": 28,
            "reminder_offsets": [2, 3],
        },
    )
    assert response.status_code == 200
    factory = sessionmaker(bind=store)
    with Session(store) as db:
        user_id = db.scalar(select(User.id).where(User.email == credentials["email"]))
        jobs = list(
            db.scalars(select(Job).where(Job.user_id == user_id).order_by(Job.scheduled_at))
        )
        assert len(jobs) == 2
        return factory, user_id, jobs[0].scheduled_at, headers


@pytest.mark.postgres
def test_claims_consent_and_fake_delivery(client, signup, store):
    factory, user_id, instant, headers = schedule(client, signup, store)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: run_due(factory, instant), range(2)))
    with factory() as db:
        mail = list(
            db.scalars(select(Mail).where(Mail.user_id == user_id, Mail.purpose == "reminder"))
        )
        assert len(mail) == 1
        assert mail[0].subject == "Your Spot-On reminder"
        assert "Estimated period window" not in mail[0].body
        token = mail[0].body.split("#token=")[-1]
    assert (
        client.post("/api/v1/notifications/unsubscribe", json={"token": token}).status_code == 200
    )
    assert client.get("/api/v1/notifications/settings").json()["reminders_enabled"] is False
    assert (
        client.post("/api/v1/notifications/unsubscribe", json={"token": token}).status_code == 200
    )
    with factory() as db:
        statuses = set(db.scalars(select(Job.status).where(Job.user_id == user_id)))
        assert statuses == {"accepted", "cancelled"}


@pytest.mark.postgres
def test_lease_retry_and_unknown_outcome(client, signup, store):
    factory, user_id, instant, headers = schedule(client, signup, store)
    first_claim = claim(factory, instant)
    assert first_claim[0] == user_id
    recovered = claim(factory, instant + timedelta(minutes=3))
    assert recovered[:2] == first_claim[:2] and recovered[2] != first_claim[2]
    process(factory, first_claim, instant)

    def transient(*_):
        raise TransientDeliveryError()

    def ambiguous(*_):
        raise UnknownDeliveryError()

    process(factory, recovered, instant + timedelta(minutes=3), send=transient)
    with factory() as db:
        job = db.get(Job, recovered[1])
        assert job.status == "pending" and job.attempts == 1
        retry_at = job.next_attempt_at
    retry = claim(factory, retry_at)
    process(factory, retry, retry_at, send=ambiguous)
    with factory() as db:
        job = db.get(Job, recovered[1])
        assert job.status == "unknown" and job.attempts == 2
    assert (
        client.patch(
            "/api/v1/users/me/preferences", headers=headers, json={"reminders_enabled": False}
        ).status_code
        == 200
    )
