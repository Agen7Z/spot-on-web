from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app


def test_liveness_does_not_need_a_database():
    with TestClient(create_app(Settings(_env_file=None, database_url=None))) as client:
        response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["Cache-Control"] == "no-store"
    assert UUID(response.headers["X-Request-ID"]).version == 4


def test_readiness_without_database_is_unavailable():
    with TestClient(create_app(Settings(_env_file=None, database_url=None))) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "code": "unavailable",
        "message": "The service is temporarily unavailable.",
        "request_id": response.headers["X-Request-ID"],
    }


def test_database_failure_does_not_expose_connection_details(caplog):
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://test:synthetic-secret@127.0.0.1:1/spot_on_test",
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert "synthetic-secret" not in response.text + caplog.text
    assert "127.0.0.1" not in response.text + caplog.text


def test_production_does_not_serve_interactive_docs():
    settings = Settings(_env_file=None, environment="production", database_url=None)
    with TestClient(create_app(settings)) as client:
        for path in ("/docs", "/openapi.json", "/api/v1/unknown"):
            response = client.get(path)
            assert response.status_code == 404
            assert response.json()["code"] == "not_found"
            assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_invalid_database_url_is_redacted():
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, database_url="mysql://test:synthetic-secret@db/spot_on")

    assert "Expected a PostgreSQL URL" in str(error.value)
    assert "synthetic-secret" not in str(error.value)


def test_public_preview_can_start_before_google_credentials_are_added():
    settings = Settings(
        _env_file=None,
        environment="classroom",
        public_demo_enabled=True,
        app_origin="https://preview.example.com",
        database_url="postgresql+psycopg://test@127.0.0.1:1/spot_on_test",
    )
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/auth/methods").json() == {
            "google": False,
            "password": False,
            "local": False,
            "public_demo": True,
        }
        assert client.get("/api/v1/auth/google/start", follow_redirects=False).status_code == 404


def test_request_body_limit_keeps_standard_error_and_headers():
    settings = Settings(_env_file=None, database_url=None)
    with TestClient(create_app(settings)) as client:
        response = client.post("/api/v1/auth/register", content=b"x" * (65 * 1024))
    assert response.status_code == 413
    assert response.json()["code"] == "body_too_large"
    assert response.json()["request_id"] == response.headers["X-Request-ID"]
    assert response.headers["Cache-Control"] == "no-store"
