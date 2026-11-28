from typing import Annotated

from authlib.integrations.base_client import OAuthError
from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, HTTPException, Query, Request
from httpx import HTTPError
from joserfc.errors import JoseError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool
from starlette.responses import RedirectResponse

from app.core.config import Settings
from app.modules.accounts.models import Profile, User
from app.modules.accounts.router import new_user, throttle
from app.modules.accounts.security import (
    PUBLIC_DEMO_SUBJECT,
    Db,
    create_session,
    digest,
    dummy_hash,
    now,
)
from app.modules.dashboard import seed_demo

router = APIRouter(prefix="/api/v1/auth/google", tags=["auth"])
CALLBACK = "/api/v1/auth/google/callback"
FAILURE = "/login?google=unavailable"
RETURN_PATHS = {"/privacy", "/settings"}


def google_client(settings: Settings):
    oauth = OAuth()
    return oauth.register(
        name="google",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret.get_secret_value(),
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email", "code_challenge_method": "S256", "timeout": 10},
    )


@router.get("/start")
async def start(request: Request, db: Db, next_path: Annotated[str, Query(alias="next")] = ""):
    client = request.app.state.google
    if client is None:
        raise HTTPException(404)
    await run_in_threadpool(throttle, request, db, "google-start", limit=30)
    request.session.clear()
    if next_path in RETURN_PATHS:
        request.session["next"] = next_path
    params = {"prompt": "select_account"} if next_path in RETURN_PATHS else {}
    try:
        return await client.authorize_redirect(
            request, request.app.state.settings.origin + CALLBACK, **params
        )
    except (HTTPError, OAuthError):
        return RedirectResponse(FAILURE, status_code=303)


def sign_in(request: Request, db: Db, claims, next_path: str | None) -> RedirectResponse:
    settings = request.app.state.settings
    if not claims or claims.get("email_verified") is not True:
        return RedirectResponse(FAILURE, status_code=303)
    email = claims.get("email", "")
    subject = claims.get("sub", "")
    if (
        not isinstance(email, str)
        or not 0 < len(email) <= 254
        or "@" not in email
        or not isinstance(subject, str)
        or not 0 < len(subject) <= 255
    ):
        return RedirectResponse(FAILURE, status_code=303)
    email = email.casefold()
    if not settings.permits_account(email):
        return RedirectResponse("/login?google=invite", status_code=303)
    if settings.public_demo:
        pseudonym = digest(PUBLIC_DEMO_SUBJECT + subject)
        subject = PUBLIC_DEMO_SUBJECT + pseudonym
        email = f"demo-{pseudonym}@example.com"
    try:
        user = db.scalar(select(User).where(User.google_subject == subject).with_for_update())
        if user is None:
            if db.scalar(select(User.id).where(User.email == email)) is not None:
                return RedirectResponse("/login?google=existing", status_code=303)
            user = new_user(db, email, dummy_hash(), demo=settings.public_demo)
            user.google_subject = subject
            user.verified_at = now()
            if settings.public_demo:
                seed_demo(db, user)
        elif user.email != email:
            user.email = email
        db.flush()
        profile = db.get(Profile, user.id)
        target = (
            next_path
            if next_path in RETURN_PATHS
            else ("/home" if profile.adult_confirmed else "/onboarding")
        )
        response = RedirectResponse(target, status_code=303)
        create_session(request, response, db, user)
    except IntegrityError:
        db.rollback()
        return RedirectResponse(FAILURE, status_code=303)
    return response


@router.get("/callback")
async def callback(request: Request, db: Db) -> RedirectResponse:
    client = request.app.state.google
    if client is None:
        raise HTTPException(404)
    next_path = request.session.pop("next", None)
    try:
        # Authlib validates OAuth state, the ID token signature, audience, issuer, and nonce.
        token = await client.authorize_access_token(request)
    except (HTTPError, OAuthError, JoseError, ValueError):
        return RedirectResponse(FAILURE, status_code=303)
    finally:
        request.session.clear()
    return await run_in_threadpool(sign_in, request, db, token.get("userinfo"), next_path)
