import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware
from starlette.responses import Response

from app.core.config import Settings, get_settings
from app.core.errors import APIError, error_response, http_error, validation_error
from app.core.middleware import BodyLimit
from app.core.spa import CSP, mount_journal
from app.db.session import make_engine
from app.modules.accounts.google import google_client
from app.modules.accounts.google import router as google_router
from app.modules.accounts.router import router as accounts_router
from app.modules.checkins.router import router as checkins_router
from app.modules.cycles.router import router as cycles_router
from app.modules.dashboard import router as dashboard_router
from app.modules.notifications.router import router as notifications_router
from app.modules.onboarding import router as onboarding_router
from app.modules.periods.router import router as periods_router
from app.modules.privacy.router import router as privacy_router
from app.modules.recommendations.router import router as recommendations_router

logger = logging.getLogger(__name__)
health = APIRouter(prefix="/api/v1/health", tags=["health"])


class HealthStatus(BaseModel):
    status: Literal["ok", "ready"]


@health.get("/live")
def live() -> HealthStatus:
    return HealthStatus(status="ok")


@health.get("/ready", response_model=HealthStatus, responses={503: {"model": APIError}})
def ready(request: Request) -> HealthStatus | Response:
    engine = request.app.state.engine
    if engine is not None:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return HealthStatus(status="ready")
        except SQLAlchemyError:
            logger.warning("database_unavailable request_id=%s", request.state.request_id)
    return error_response(request, 503, "unavailable", "The service is temporarily unavailable.")


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        engine = make_engine(config)
        application.state.settings = config
        application.state.google = google_client(config) if config.google_enabled else None
        application.state.engine = engine
        application.state.session_factory = sessionmaker(bind=engine, expire_on_commit=False)
        try:
            yield
        finally:
            if engine is not None:
                engine.dispose()

    public_docs = config.local_mode
    application = FastAPI(
        title="Spot-On",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if public_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if public_docs else None,
    )
    application.add_exception_handler(HTTPException, http_error)
    application.add_exception_handler(RequestValidationError, validation_error)
    application.add_middleware(BodyLimit)
    if config.google_enabled:
        application.add_middleware(
            SessionMiddleware,
            secret_key=config.oauth_session_secret.get_secret_value(),
            session_cookie="spot_on_oauth",
            max_age=600,
            same_site="lax",
            path="/api/v1/auth/google",
            https_only=config.secure_cookies or not config.local_mode,
        )
    application.include_router(health)
    application.include_router(accounts_router)
    application.include_router(google_router)
    application.include_router(cycles_router)
    application.include_router(checkins_router)
    application.include_router(notifications_router)
    application.include_router(onboarding_router)
    application.include_router(dashboard_router)
    application.include_router(periods_router)
    application.include_router(privacy_router)
    application.include_router(recommendations_router)
    if config.frontend_dir:
        mount_journal(application, config.frontend_dir)

    @application.middleware("http")
    async def response_metadata(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.request_id = uuid4().hex
        try:
            allowed_demo_writes = {
                ("POST", "/api/v1/auth/logout"),
                ("DELETE", "/api/v1/privacy/account"),
            }
            if (
                config.public_demo
                and request.method not in {"GET", "HEAD", "OPTIONS"}
                and (request.method, request.url.path) not in allowed_demo_writes
            ):
                response = error_response(
                    request, 403, "demo_read_only", "This public demo uses sample records."
                )
            else:
                response = await call_next(request)
        except Exception:
            logger.error("unhandled_request request_id=%s", request.state.request_id)
            response = error_response(request, 500, "internal_error", "The request failed.")
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        if not config.local_mode:
            response.headers["Content-Security-Policy"] = CSP
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    return application


app = create_app()
