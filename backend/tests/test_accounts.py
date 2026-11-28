from datetime import timedelta
from uuid import uuid4

import pytest
from conftest import PASSWORD, mail_code
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.accounts.models import BrowserSession, User
from app.modules.accounts.security import COOKIE, digest, now

pytestmark = pytest.mark.postgres


def test_auth_lifecycle_and_privacy_headers(client, store, signup):
    assert client.get("/api/v1/auth/session").status_code == 401
    credentials, headers = signup()
    cookie = client.cookies[COOKIE]
    with Session(store) as db:
        user = db.scalar(select(User).where(User.email == credentials["email"]))
        assert user.password_hash.startswith("$argon2id$")
        assert PASSWORD not in user.password_hash
        assert db.scalar(
            select(BrowserSession.token_hash).where(
                BrowserSession.user_id == user.id,
            )
        ) == digest(cookie)
    assert (
        client.patch("/api/v1/users/me/preferences", json={"tracking_only": True}).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/users/me/preferences",
            headers={
                **headers,
                "Origin": "https://example.org",
            },
            json={"reminders_enabled": True},
        ).status_code
        == 403
    )
    response = client.patch(
        "/api/v1/notifications/settings",
        headers=headers,
        json={
            "reminders_enabled": True,
            "reminder_offsets": [3, 2],
        },
    )
    assert response.status_code == 200
    assert response.json()["reminder_offsets"] == [2, 3]
    assert response.headers["cache-control"] == "no-store"
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    client.cookies.set(COOKIE, cookie, path="/api")
    assert client.get("/api/v1/auth/session").status_code == 401


def test_recovery_is_generic_single_use_and_revokes_session(client, store, signup):
    credentials, _ = signup()
    assert (
        client.post(
            "/api/v1/auth/verify-email", json={"token": "x" * 32, "password": PASSWORD}
        ).status_code
        == 400
    )
    response = client.post("/api/v1/auth/forgot-password", json={"email": credentials["email"]})
    unknown = client.post(
        "/api/v1/auth/forgot-password",
        json={
            "email": f"absent-{uuid4().hex}@example.com",
        },
    )
    assert response.status_code == unknown.status_code == 202
    assert response.json() == unknown.json()
    code = mail_code(store, credentials["email"], "reset")
    data = {"token": code, "password": "Changed synthetic password"}
    assert client.post("/api/v1/auth/reset-password", json=data).status_code == 200
    assert client.post("/api/v1/auth/reset-password", json=data).status_code == 400
    assert client.get("/api/v1/auth/session").status_code == 401
    assert client.post("/api/v1/auth/login", json=credentials).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login",
            json={
                **credentials,
                "password": data["password"],
            },
        ).status_code
        == 200
    )


def test_session_expiry(client, store, signup):
    signup()
    with Session(store) as db:
        db.execute(
            update(BrowserSession)
            .where(
                BrowserSession.token_hash == digest(client.cookies[COOKIE]),
            )
            .values(last_seen_at=now() - timedelta(hours=13))
        )
        db.commit()
    assert client.get("/api/v1/auth/session").status_code == 401
