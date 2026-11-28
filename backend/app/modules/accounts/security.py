from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from hashlib import sha256
from secrets import compare_digest, token_urlsafe
from typing import Annotated
from zoneinfo import ZoneInfo

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.modules.accounts.models import BrowserSession, Profile, User

COOKIE = "spot_on_session"
ABSOLUTE = timedelta(days=7)
IDLE = timedelta(hours=12)
PUBLIC_DEMO_SUBJECT = "public-demo:"
hasher = PasswordHasher()
Db = Annotated[Session, Depends(get_session)]


def now() -> datetime:
    return datetime.now(UTC)


def local_date(db: Db, user: User) -> date:
    return now().astimezone(ZoneInfo(db.get(Profile, user.id).timezone)).date()


def digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def public_demo_user(user: User) -> bool:
    return bool(user.demo and (user.google_subject or "").startswith(PUBLIC_DEMO_SUBJECT))


@lru_cache
def dummy_hash() -> str:
    return hasher.hash(token_urlsafe(32))


def verify_password(stored: str, candidate: str) -> bool:
    try:
        return hasher.verify(stored, candidate)
    except (InvalidHashError, VerificationError):
        return False


def check_origin(request: Request) -> None:
    configured = request.app.state.settings.origin
    current = f"{request.url.scheme}://{request.url.netloc}"
    if request.headers.get("origin") != (configured or current):
        raise HTTPException(403, "This request must come from Spot-On.")


def create_session(request: Request, response: Response, db: Session, user: User) -> BrowserSession:
    previous = request.cookies.get(COOKIE)
    if previous:
        row = db.scalar(select(BrowserSession).where(BrowserSession.token_hash == digest(previous)))
        if row:
            row.revoked_at = now()
    token = token_urlsafe(32)
    instant = now()
    session = BrowserSession(
        user_id=user.id,
        token_hash=digest(token),
        csrf=token_urlsafe(32),
        created_at=instant,
        last_seen_at=instant,
        expires_at=instant + ABSOLUTE,
    )
    db.add(session)
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(ABSOLUTE.total_seconds()),
        httponly=True,
        samesite="strict",
        secure=(
            request.app.state.settings.secure_cookies or not request.app.state.settings.local_mode
        ),
        path="/api",
    )
    return session


def authenticate(request: Request, db: Db) -> tuple[User, BrowserSession]:
    token = request.cookies.get(COOKIE, "")
    session = db.scalar(select(BrowserSession).where(BrowserSession.token_hash == digest(token)))
    instant = now()
    if (
        not session
        or session.revoked_at
        or session.expires_at <= instant
        or session.last_seen_at + IDLE <= instant
    ):
        raise HTTPException(401, "Sign in to continue.")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        check_origin(request)
        if not compare_digest(
            request.headers.get("x-csrf-token", "").encode(), session.csrf.encode()
        ):
            raise HTTPException(403, "Refresh the page and try again.")
    user = db.get(User, session.user_id)
    settings = request.app.state.settings
    if (
        not user
        or public_demo_user(user) != settings.public_demo
        or not settings.permits_account(user.email)
    ):
        raise HTTPException(401, "Sign in to continue.")
    if instant - session.last_seen_at > timedelta(minutes=5):
        session.last_seen_at = instant
        db.commit()
    return user, session


Actor = Annotated[tuple[User, BrowserSession], Depends(authenticate)]


def tracking_access(actor: Actor, db: Db) -> User:
    profile = db.get(Profile, actor[0].id)
    if not profile or not profile.adult_confirmed:
        raise HTTPException(403, "Complete onboarding to access tracking.")
    return actor[0]


Tracker = Annotated[User, Depends(tracking_access)]
