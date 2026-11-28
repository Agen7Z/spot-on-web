from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from app.modules.accounts.email import deliver_code
from app.modules.accounts.models import (
    AuthToken,
    BrowserSession,
    Consent,
    Mail,
    Preferences,
    Profile,
    RateBucket,
    User,
)
from app.modules.accounts.schemas import (
    Credentials,
    EmailInput,
    PasswordInput,
    PreferenceInput,
    ProfileInput,
    ResetInput,
    VerifyInput,
)
from app.modules.accounts.security import (
    COOKIE,
    Actor,
    Db,
    check_origin,
    create_session,
    digest,
    dummy_hash,
    hasher,
    now,
    public_demo_user,
    token_urlsafe,
    verify_password,
)
from app.modules.cycles.service import refresh_tracking

router = APIRouter(prefix="/api/v1")
auth = APIRouter(prefix="/auth", tags=["auth"])


def throttle(request: Request, db: Db, scope: str, identity: str = "", limit: int = 12) -> None:
    instant = now()
    bucket = int(instant.timestamp()) // 900
    ip = request.client.host if request.client else "local"
    keys = [digest(f"{scope}:{ip}:{bucket}")]
    if identity:
        keys.append(digest(f"{scope}:account:{identity}:{bucket}"))
    for key in keys:
        statement = insert(RateBucket).values(
            key=key, expires_at=instant + timedelta(minutes=30), attempts=1
        )
        attempts = db.scalar(
            statement.on_conflict_do_update(
                index_elements=[RateBucket.key],
                set_={"attempts": RateBucket.attempts + 1},
            ).returning(RateBucket.attempts)
        )
        if attempts and attempts > limit:
            db.commit()
            raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")
    db.execute(delete(RateBucket).where(RateBucket.expires_at < instant))
    db.commit()


def issue_token(request: Request, db: Db, user: User, purpose: str, lifetime: timedelta) -> None:
    token = token_urlsafe(32)
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == purpose,
            AuthToken.used_at.is_(None),
        )
        .values(used_at=now())
    )
    db.execute(delete(Mail).where(Mail.user_id == user.id, Mail.purpose == purpose))
    db.add(
        AuthToken(
            user_id=user.id, purpose=purpose, token_hash=digest(token), expires_at=now() + lifetime
        )
    )
    subject = "Verify your Spot-On email" if purpose == "verify" else "Reset your Spot-On password"
    settings = request.app.state.settings
    if settings.local_mode:
        db.add(Mail(user_id=user.id, purpose=purpose, subject=subject, body=token))
    db.commit()
    if not settings.local_mode:
        deliver_code(settings, user.email, purpose, subject, token)


def consume_token(db: Db, token: str, purpose: str) -> User:
    # Lock the account first to serialize issuance and consumption in the same order.
    token_hash = digest(token)
    account = db.scalar(
        select(AuthToken.user_id).where(
            AuthToken.token_hash == token_hash,
            AuthToken.purpose == purpose,
        )
    )
    user = db.scalar(select(User).where(User.id == account).with_for_update()) if account else None
    if not user:
        raise HTTPException(400, "This code is invalid or expired.")
    record = db.scalar(
        select(AuthToken).where(AuthToken.token_hash == token_hash).with_for_update()
    )
    if not record or record.used_at or record.expires_at <= now():
        raise HTTPException(400, "This code is invalid or expired.")
    record.used_at = now()
    db.execute(delete(Mail).where(Mail.user_id == user.id, Mail.purpose == purpose))
    return user


def new_user(db: Db, email: str, password_hash: str, *, demo: bool = False) -> User:
    user = User(
        email=email, password_hash=password_hash, demo=demo, verified_at=now() if demo else None
    )
    db.add(user)
    db.flush()
    db.add_all([Profile(user_id=user.id), Preferences(user_id=user.id)])
    return user


def session_payload(db: Db, user: User, session: BrowserSession) -> dict:
    profile = db.get(Profile, user.id)
    return {
        "user": {
            "id": user.id,
            "email": user.email,
            "demo": user.demo,
            "login_method": "google" if user.google_subject else "password",
            "public_demo": public_demo_user(user),
        },
        "csrf_token": session.csrf,
        "onboarded": bool(profile and profile.adult_confirmed),
    }


def password_auth(request: Request) -> None:
    if not request.app.state.settings.password_enabled:
        raise HTTPException(404)


@auth.get("/methods")
def auth_methods(request: Request) -> dict:
    settings = request.app.state.settings
    return {
        "google": settings.google_enabled,
        "password": settings.password_enabled,
        "local": settings.local_mode,
        "public_demo": settings.public_demo,
    }


def code_message(request: Request, purpose: str) -> dict:
    location = "the local mailbox" if request.app.state.settings.local_mode else "your email"
    return {"message": f"If eligible, a {purpose} code is available in {location}."}


password_write = [Depends(check_origin), Depends(password_auth)]


@auth.post("/register", status_code=202, dependencies=password_write)
def register(data: Credentials, request: Request, db: Db) -> dict:
    email = data.email.casefold()
    throttle(request, db, "register", email)
    hashed = hasher.hash(data.password)
    message = code_message(request, "verification")
    if not request.app.state.settings.permits_account(email):
        return message
    try:
        user = db.scalar(select(User).where(User.email == email).with_for_update())
        if user is None:
            user = new_user(db, email, hashed)
        elif user.verified_at:
            return message
        else:
            user.password_hash = hashed
        issue_token(request, db, user, "verify", timedelta(hours=24))
    except IntegrityError:
        db.rollback()
    return message


@auth.post("/verify-email", dependencies=password_write)
def verify(data: VerifyInput, request: Request, db: Db) -> dict:
    throttle(request, db, "verify")
    user = consume_token(db, data.token, "verify")
    if not request.app.state.settings.permits_account(user.email) or not verify_password(
        user.password_hash, data.password
    ):
        raise HTTPException(400, "This code or registration password is invalid.")
    user.verified_at = now()
    db.commit()
    return {"message": "Email verified. You can now sign in."}


@auth.post("/login", dependencies=password_write)
def login(data: Credentials, request: Request, response: Response, db: Db) -> dict:
    email = data.email.casefold()
    throttle(request, db, "login", email)
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    valid = verify_password(user.password_hash if user else dummy_hash(), data.password)
    if (
        not valid
        or not user
        or not user.verified_at
        or user.google_subject
        or not request.app.state.settings.permits_account(email)
    ):
        raise HTTPException(401, "The credentials are invalid or the account is unverified.")
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(data.password)
    session = create_session(request, response, db, user)
    return session_payload(db, user, session)


@auth.post("/forgot-password", status_code=202, dependencies=password_write)
def forgot(data: EmailInput, request: Request, db: Db) -> dict:
    email = data.email.casefold()
    throttle(request, db, "recover", email)
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if (
        user
        and user.verified_at
        and not user.demo
        and not user.google_subject
        and request.app.state.settings.permits_account(email)
    ):
        issue_token(request, db, user, "reset", timedelta(minutes=30))
    return code_message(request, "reset")


@auth.post("/reset-password", dependencies=password_write)
def reset(data: ResetInput, request: Request, db: Db) -> dict:
    throttle(request, db, "reset")
    user = consume_token(db, data.token, "reset")
    if user.google_subject or not request.app.state.settings.permits_account(user.email):
        raise HTTPException(400, "This code is invalid or expired.")
    user.password_hash = hasher.hash(data.password)
    db.execute(
        update(BrowserSession).where(BrowserSession.user_id == user.id).values(revoked_at=now())
    )
    db.commit()
    return {"message": "Password reset. Sign in with your new password."}


@auth.get("/session")
def get_browser_session(actor: Actor, db: Db) -> dict:
    return session_payload(db, *actor)


@auth.post("/logout", status_code=204)
def logout(actor: Actor, db: Db, response: Response) -> None:
    actor[1].revoked_at = now()
    db.commit()
    response.delete_cookie(COOKIE, path="/api")


@auth.post("/revoke-others")
def revoke_others(data: PasswordInput, actor: Actor, db: Db, request: Request) -> dict:
    throttle(request, db, "reauth", str(actor[0].id))
    if not verify_password(actor[0].password_hash, data.password):
        raise HTTPException(403, "The password is incorrect.")
    db.execute(
        update(BrowserSession)
        .where(
            BrowserSession.user_id == actor[0].id,
            BrowserSession.id != actor[1].id,
        )
        .values(revoked_at=now())
    )
    db.commit()
    return {"message": "Other sessions were signed out."}


def profile_payload(profile: Profile) -> dict:
    return {
        key: getattr(profile, key)
        for key in (
            "timezone",
            "display_name",
            "adult_confirmed",
            "tracking_only",
            "cycle_context",
        )
    }


def preferences_payload(preferences: Preferences) -> dict:
    return {key: getattr(preferences, key) for key in PreferenceInput.model_fields}


@router.get("/users/me", tags=["settings"])
def get_profile(actor: Actor, db: Db) -> dict:
    return profile_payload(db.get(Profile, actor[0].id))


def lock_account(db: Db, user: User) -> None:
    if db.scalar(select(User.id).where(User.id == user.id).with_for_update()) is None:
        raise HTTPException(401, "Sign in to continue.")


@router.patch("/users/me", tags=["settings"])
def update_profile(data: ProfileInput, actor: Actor, db: Db) -> dict:
    lock_account(db, actor[0])
    profile = db.get(Profile, actor[0].id)
    if not profile.adult_confirmed:
        db.add(Consent(user_id=actor[0].id, purpose="tracking", granted=True))
    for key, value in data.model_dump(exclude={"tracking_consent"}).items():
        setattr(profile, key, value)
    refresh_tracking(db, actor[0])
    db.commit()
    return profile_payload(profile)


@router.get("/users/me/preferences", tags=["settings"])
@router.get("/notifications/settings", tags=["notifications"])
def get_preferences(actor: Actor, db: Db) -> dict:
    return preferences_payload(db.get(Preferences, actor[0].id))


@router.patch("/users/me/preferences", tags=["settings"])
@router.patch("/notifications/settings", tags=["notifications"])
def update_preferences(data: PreferenceInput, actor: Actor, db: Db) -> dict:
    lock_account(db, actor[0])
    preferences = db.get(Preferences, actor[0].id)
    if data.reminders_enabled and not db.get(Profile, actor[0].id).adult_confirmed:
        raise HTTPException(409, "Complete onboarding before enabling reminders.")
    values = data.model_dump(exclude_unset=True)
    if "reminders_enabled" in values and preferences.reminders_enabled != data.reminders_enabled:
        db.add(Consent(user_id=actor[0].id, purpose="reminders", granted=data.reminders_enabled))
    for key, value in values.items():
        setattr(preferences, key, value)
    refresh_tracking(db, actor[0])
    db.commit()
    return preferences_payload(preferences)


router.include_router(auth)
