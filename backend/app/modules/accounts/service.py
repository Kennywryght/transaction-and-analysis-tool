import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.modules.accounts import repository as repo
from app.modules.accounts.models import EmailToken, LoginThrottle, User, UserSession

hasher = PasswordHasher()  # Argon2id (FR-004)
DUMMY_HASH = hasher.hash("timing-equaliser")
ACCESS, REFRESH = timedelta(minutes=15), timedelta(days=14)
mail_log = logging.getLogger("app.mail")


def now() -> datetime:
    return datetime.now(UTC)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def send_link(db: Session, user: User, purpose: str) -> None:
    repo.delete_tokens(db, user.id, purpose)
    token = secrets.token_urlsafe(32)
    life = timedelta(hours=24 if purpose == "verify" else 1)
    db.add(EmailToken(token_hash=digest(token), user_id=user.id, purpose=purpose,
                      expires=now() + life))
    # DEVELOPMENT ONLY: replace with an email sender before any deployment.
    link = f"{get_settings().app_url}/{purpose}#token={token}"
    mail_log.warning("%s link for %s: %s", purpose, user.email, link)


def register(db: Session, email: str, name: str, password: str) -> None:
    hashed = hasher.hash(password)
    user = repo.user_by_email(db, email)
    if user is None:
        user = User(email=email, name=name, password_hash=hashed)
        db.add(user)
        db.flush()
    if user.verified_at is None:
        send_link(db, user, "verify")
    db.commit()


def consume(db: Session, token: str, purpose: str) -> User:
    row = db.get(EmailToken, digest(token), with_for_update=True)
    if row is None or row.purpose != purpose or row.expires < now():
        raise AppError(400, "invalid_token", "This link is invalid or has expired.")
    user = db.get_one(User, row.user_id)
    db.delete(row)
    user.verified_at = user.verified_at or now()
    return user


def verify(db: Session, token: str) -> None:
    consume(db, token, "verify")
    db.commit()


def request_reset(db: Session, email: str) -> None:
    if user := repo.user_by_email(db, email):
        send_link(db, user, "reset")
        db.commit()


def reset_password(db: Session, token: str, password: str) -> None:
    user = consume(db, token, "reset")
    user.password_hash = hasher.hash(password)
    repo.delete_sessions(db, user.id)
    if throttle := db.get(LoginThrottle, user.email):
        db.delete(throttle)
    db.commit()


def issue(session: UserSession) -> tuple[str, str]:
    access, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    session.access_hash, session.refresh_hash = digest(access), digest(refresh)
    session.access_expires, session.refresh_expires = now() + ACCESS, now() + REFRESH
    return access, refresh


def login(db: Session, email: str, password: str) -> tuple[str, str]:
    throttle = db.get(LoginThrottle, email, with_for_update=True)
    if throttle and throttle.locked_until and throttle.locked_until > now():
        raise AppError(429, "too_many_attempts", "Too many attempts. Try again later.")
    user = repo.user_by_email(db, email)
    try:
        hasher.verify(user.password_hash if user else DUMMY_HASH, password)
        valid = user is not None
    except VerifyMismatchError:
        valid = False
    if not valid or user is None:
        if throttle is None:
            throttle = LoginThrottle(email=email, failures=0)
            db.add(throttle)
        throttle.failures += 1
        n = throttle.failures
        if n >= 3:  # FR-005: 2 s, 4 s, then 15 minutes
            throttle.locked_until = now() + timedelta(seconds=900 if n >= 5 else 2 ** (n - 2))
        db.commit()
        raise AppError(401, "invalid_credentials", "Wrong email or password.")
    if user.verified_at is None:
        raise AppError(403, "email_unverified", "Verify your email before signing in.")
    if user.disabled_at:
        raise AppError(403, "disabled", "This account is disabled. Contact an administrator.")
    if throttle:
        db.delete(throttle)
    session = UserSession(user_id=user.id)
    tokens = issue(session)
    db.add(session)
    db.commit()
    return tokens


def authenticate(db: Session, access: str) -> UserSession:
    session = repo.session_by_access(db, digest(access))
    if session is None or session.access_expires < now():
        raise AppError(401, "not_signed_in", "Sign in to continue.")
    if db.get_one(User, session.user_id).disabled_at:
        raise AppError(401, "not_signed_in", "Sign in to continue.")
    return session


def refresh(db: Session, token: str) -> tuple[str, str]:
    session = repo.session_by_refresh(db, digest(token))
    if session is None or session.refresh_expires < now():
        raise AppError(401, "not_signed_in", "Sign in to continue.")
    if db.get_one(User, session.user_id).disabled_at:
        raise AppError(401, "not_signed_in", "Sign in to continue.")
    tokens = issue(session)
    db.commit()
    return tokens
