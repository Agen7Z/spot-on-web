from datetime import date, timedelta
from time import time
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from joserfc import jwt
from joserfc.jwk import RSAKey
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from app.modules.accounts.models import Mail, User

ORIGIN = "https://classroom.example.com"
PREFIX = "/api/v1"
pytestmark = pytest.mark.postgres


def browser_for(postgres_url, email, **options):
    return TestClient(
        create_app(
            Settings(
                _env_file=None,
                environment="classroom",
                database_url=postgres_url,
                app_origin=ORIGIN,
                classroom_emails=email,
                **options,
            )
        ),
        base_url=ORIGIN,
        headers={"Origin": ORIGIN},
        client=(uuid4().hex, 50000),
    )


def test_classroom_google_sign_in_and_three_start_dates(postgres_url):
    email = f"class-{uuid4().hex}@example.com"
    with browser_for(
        postgres_url,
        email,
        google_client_id="synthetic-id",
        google_client_secret="synthetic-secret",
        oauth_session_secret="s" * 40,
    ) as browser:
        assert browser.get(f"{PREFIX}/auth/methods").json() == {
            "google": True,
            "password": False,
            "local": False,
            "public_demo": False,
        }
        assert browser.post(f"{PREFIX}/auth/demo").status_code == 404
        assert (
            browser.post(
                f"{PREFIX}/auth/register",
                json={
                    "email": email,
                    "password": "Synthetic password 2026",
                },
            ).status_code
            == 404
        )
        google = browser.app.state.google
        key = RSAKey.generate_key(2048, parameters={"kid": "test-key"})
        google.server_metadata.update(
            {
                "_loaded_at": 1,
                "authorization_endpoint": "https://accounts.google.com/o/oauth2/v2/auth",
                "issuer": "https://accounts.google.com",
                "jwks": {"keys": [key.as_dict()]},
            }
        )
        redirect = browser.get(f"{PREFIX}/auth/google/start", follow_redirects=False)
        assert redirect.status_code == 302
        parameters = parse_qs(urlsplit(redirect.headers["location"]).query)
        assert parameters["redirect_uri"] == [ORIGIN + "/api/v1/auth/google/callback"]
        assert parameters["code_challenge_method"] == ["S256"]
        assert parameters["nonce"] and parameters["state"]
        assert "secure" in redirect.headers["set-cookie"].lower()
        reject = browser.get(
            f"{PREFIX}/auth/google/callback?state=wrong&code=bad", follow_redirects=False
        )
        assert reject.headers["location"] == "/login?google=unavailable"

        async def exchange(**options):
            assert options["code"] == "synthetic-code" and options["code_verifier"]
            instant = int(time())
            return {
                "id_token": jwt.encode(
                    {"alg": "RS256", "kid": "test-key"},
                    {
                        "iss": "https://accounts.google.com",
                        "aud": "synthetic-id",
                        "sub": email,
                        "email": email,
                        "email_verified": True,
                        "iat": instant,
                        "exp": instant + 60,
                        "nonce": parameters["nonce"][0],
                    },
                    key,
                )
            }

        google.fetch_access_token = exchange

        def callback():
            return browser.get(
                f"{PREFIX}/auth/google/callback",
                params={
                    "code": "synthetic-code",
                    "state": parameters["state"][0],
                },
                follow_redirects=False,
            )

        redirect = browser.get(f"{PREFIX}/auth/google/start", follow_redirects=False)
        parameters = parse_qs(urlsplit(redirect.headers["location"]).query)
        response = callback()
        assert response.headers["location"] == "/onboarding"
        assert "secure" in response.headers["set-cookie"].lower()
        session = browser.get(f"{PREFIX}/auth/session").json()
        assert session["user"]["login_method"] == "google"
        headers = {"X-CSRF-Token": session["csrf_token"]}
        today = date.today()
        starts = [today - timedelta(days=day) for day in (68, 40, 12)]
        onboard = browser.post(
            f"{PREFIX}/users/me/onboarding",
            headers=headers,
            json={
                "profile": {"timezone": "UTC", "adult_confirmed": True, "tracking_consent": True},
                "previous_periods": [
                    {"start_date": start.isoformat(), "end_unknown": True} for start in starts
                ],
            },
        )
        assert onboard.status_code == 200, onboard.text
        dashboard = browser.get(f"{PREFIX}/dashboard").json()
        assert dashboard["prediction"]["history_count"] == 2
        assert (
            dashboard["prediction"]["predicted_start"]
            == (starts[-1] + timedelta(days=28)).isoformat()
        )
        assert dashboard["phase"]["phase"] == "uncertain"
        assert len(browser.get(f"{PREFIX}/periods").json()["items"]) == 3
        assert browser.get(f"{PREFIX}/periods?start={today}").json()["items"] == []
        assert callback().headers["location"] == "/login?google=unavailable"
        redirect = browser.get(f"{PREFIX}/auth/google/start", follow_redirects=False)
        parameters = parse_qs(urlsplit(redirect.headers["location"]).query)
        repeated = callback()
        assert repeated.headers["location"] == "/home"
        assert browser.get(f"{PREFIX}/auth/session").json()["user"]["id"] == session["user"]["id"]
        headers["X-CSRF-Token"] = browser.get(f"{PREFIX}/auth/session").json()["csrf_token"]
        assert (
            browser.request(
                "DELETE", f"{PREFIX}/privacy/account", headers=headers, json={"password": "CONFIRM"}
            ).status_code
            == 204
        )


def test_google_requires_verified_invited_email(postgres_url):
    email = f"allowed-{uuid4().hex}@example.com"
    with browser_for(
        postgres_url,
        email,
        google_client_id="synthetic-id",
        google_client_secret="synthetic-secret",
        oauth_session_secret="s" * 40,
    ) as browser:
        for account, verified, redirect in [
            (email, False, "unavailable"),
            ("other@example.com", True, "invite"),
        ]:

            async def claims(_request, address=account, valid=verified):
                return {"userinfo": {"email": address, "email_verified": valid, "sub": address}}

            browser.app.state.google.authorize_access_token = claims
            response = browser.get(f"{PREFIX}/auth/google/callback", follow_redirects=False)
            assert response.headers["location"] == f"/login?google={redirect}"
            assert browser.get(f"{PREFIX}/auth/session").status_code == 401


def test_public_google_demo_accepts_unlisted_accounts_and_uses_sample_data(postgres_url):
    email = f"visitor-{uuid4().hex}@example.com"
    with browser_for(
        postgres_url,
        "",
        public_demo_enabled=True,
        google_client_id="synthetic-id",
        google_client_secret="synthetic-secret",
        oauth_session_secret="s" * 40,
    ) as browser:

        async def claims(_request):
            return {"userinfo": {"email": email, "email_verified": True, "sub": email}}

        browser.app.state.google.authorize_access_token = claims
        assert browser.get(f"{PREFIX}/auth/methods").json()["public_demo"] is True
        response = browser.get(f"{PREFIX}/auth/google/callback", follow_redirects=False)
        assert response.headers["location"] == "/home"
        session = browser.get(f"{PREFIX}/auth/session").json()
        assert session["user"]["public_demo"] and session["onboarded"]
        assert session["user"]["email"] != email
        assert browser.get(f"{PREFIX}/dashboard").json()["prediction"]["history_count"] == 6
        assert len(browser.get(f"{PREFIX}/periods").json()["items"]) == 7
        headers = {"X-CSRF-Token": session["csrf_token"]}
        for method, path, data in [
            ("POST", "/periods", {"start_date": "2025-01-01"}),
            ("PUT", "/daily-logs/2025-01-01", {"notes": "Synthetic test"}),
            ("PATCH", "/users/me/preferences", {"reminders_enabled": True}),
            ("POST", "/auth/register", {"email": email, "password": "Synthetic password 2026"}),
        ]:
            response = browser.request(method, f"{PREFIX}{path}", json=data, headers=headers)
            assert response.json()["code"] == "demo_read_only"
        export = browser.get(f"{PREFIX}/privacy/export")
        assert export.status_code == 200 and email not in export.text
        deleted = browser.request(
            "DELETE", f"{PREFIX}/privacy/account", headers=headers, json={"password": "DELETE DEMO"}
        )
        assert deleted.status_code == 204


def test_invited_password_signup_delivers_inbox_code(postgres_url, store, monkeypatch):
    email = f"password-{uuid4().hex}@example.com"
    password = "Synthetic password 2026"
    sent = []

    def send(url, **options):
        sent.append((url, options["json"]))
        return httpx.Response(200, json={"id": "synthetic-receipt"})

    monkeypatch.setattr("app.modules.accounts.email.httpx.post", send)
    with browser_for(
        postgres_url,
        email,
        resend_api_key="synthetic-key",
        mail_from="Spot-On <account@example.com>",
    ) as browser:
        for address in ("other@example.com", email):
            register = browser.post(
                f"{PREFIX}/auth/register",
                json={
                    "email": address,
                    "password": password,
                },
            )
            assert register.status_code == 202
        assert len(sent) == 1
        url, mail = sent[0]
        assert url == "https://api.resend.com/emails"
        assert mail["to"] == [email]
        code = mail["text"].splitlines()[2]
        with Session(store) as db:
            user_id = db.scalar(select(User.id).where(User.email == email))
            assert db.scalar(select(Mail).where(Mail.user_id == user_id)) is None
        assert (
            browser.post(
                f"{PREFIX}/auth/verify-email",
                json={
                    "token": code,
                    "password": password,
                },
            ).status_code
            == 200
        )
        assert (
            browser.post(
                f"{PREFIX}/auth/login",
                json={
                    "email": email,
                    "password": password,
                },
            ).status_code
            == 200
        )
