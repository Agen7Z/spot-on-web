from datetime import timedelta

import pytest
from conftest import PASSWORD
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.modules.accounts.models import AuthToken, BrowserSession, Consent, Mail, Profile, User
from app.modules.accounts.security import now
from app.modules.checkins.models import DailyLog
from app.modules.cycles.models import Prediction
from app.modules.notifications.models import Job
from app.modules.periods.models import Period
from app.modules.recommendations.models import Feedback

pytestmark = pytest.mark.postgres


def test_export_pause_delete_and_cascade(client, signup, store):
    credentials, headers = signup()
    today = client.get("/api/v1/dashboard").json()["local_date"]
    period = client.post(
        "/api/v1/periods",
        headers=headers,
        json={
            "start_date": "2025-07-02",
            "end_date": "2025-07-05",
        },
    )
    assert period.status_code == 201
    assert (
        client.put(
            f"/api/v1/daily-logs/{today}",
            headers=headers,
            json={
                "notes": "Private synthetic notes",
            },
        ).status_code
        == 200
    )
    feedback = client.get("/api/v1/recommendations/today").json()["items"][0]
    assert (
        client.post(
            "/api/v1/recommendations/feedback",
            headers=headers,
            json={
                "content_id": feedback["id"],
                "helpful": True,
            },
        ).status_code
        == 204
    )
    assert (
        client.patch(
            "/api/v1/users/me/preferences", headers=headers, json={"reminders_enabled": True}
        ).status_code
        == 200
    )

    result = client.get("/api/v1/privacy/export")
    assert result.headers["Cache-Control"] == "no-store"
    assert result.headers["Content-Disposition"].startswith("attachment")
    export = result.json()
    assert export["account"]["email"] == credentials["email"]
    assert export["checkins"][0]["notes"] == "Private synthetic notes"
    for item in ["password_hash", "token_hash", "csrf_token", PASSWORD]:
        assert item not in result.text
    logout = {"password": PASSWORD}
    pause = client.post("/api/v1/privacy/revoke-tracking", headers=headers, json=logout)
    assert pause.status_code == 204
    assert client.get("/api/v1/dashboard").status_code == 403
    assert client.get("/api/v1/notifications/settings").json()["reminders_enabled"] is False
    assert client.get("/api/v1/privacy/export").status_code == 200
    assert (
        client.request(
            "DELETE",
            "/api/v1/privacy/account",
            headers=headers,
            json={
                "password": "incorrect",
            },
        ).status_code
        == 403
    )

    user_id = client.get("/api/v1/auth/session").json()["user"]["id"]
    deleted = client.request("DELETE", "/api/v1/privacy/account", headers=headers, json=logout)
    assert deleted.status_code == 204
    assert client.get("/api/v1/privacy/export").status_code == 401
    assert client.post("/api/v1/auth/login", json=credentials).status_code == 401
    with Session(store) as db:
        assert db.get(User, user_id) is None
        for model in [
            Profile,
            Period,
            DailyLog,
            Prediction,
            Job,
            Feedback,
            Mail,
            AuthToken,
            BrowserSession,
            Consent,
        ]:
            count = db.scalar(
                select(func.count()).select_from(model).where(model.user_id == user_id)
            )
            assert count == 0


def test_recent_export_and_onboarding_rollback(client, signup, store):
    _, headers = signup(onboarding=False)
    assert client.get("/api/v1/periods").status_code == 403
    profile = {"timezone": "Asia/Kathmandu", "adult_confirmed": True, "tracking_consent": True}
    invalid = client.post(
        "/api/v1/users/me/onboarding",
        headers=headers,
        json={
            "profile": profile,
            "first_period": {"start_date": "2099-01-01"},
        },
    )
    assert invalid.status_code == 400
    assert client.get("/api/v1/auth/session").json()["onboarded"] is False
    started = client.post(
        "/api/v1/users/me/onboarding",
        headers=headers,
        json={
            "profile": profile,
            "first_period": {"start_date": "2025-08-01", "end_date": "2025-08-03"},
        },
    )
    assert started.status_code == 200 and started.json()["onboarded"]
    with Session(store) as db:
        db.execute(
            update(BrowserSession)
            .where(
                BrowserSession.csrf == headers["X-CSRF-Token"],
            )
            .values(created_at=now() - timedelta(minutes=16))
        )
        db.commit()
    assert client.get("/api/v1/privacy/export").status_code == 403
