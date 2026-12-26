import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.accounts.models import EmailToken, User, UserSession


def user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def session_by_access(db: Session, digest: str) -> UserSession | None:
    return db.scalar(select(UserSession).where(UserSession.access_hash == digest))


def session_by_refresh(db: Session, digest: str) -> UserSession | None:
    query = select(UserSession).where(UserSession.refresh_hash == digest).with_for_update()
    return db.scalar(query)


def delete_sessions(db: Session, user_id: uuid.UUID, keep: uuid.UUID | None = None) -> None:
    query = delete(UserSession).where(UserSession.user_id == user_id)
    db.execute(query.where(UserSession.id != keep) if keep else query)


def delete_tokens(db: Session, user_id: uuid.UUID, purpose: str) -> None:
    db.execute(delete(EmailToken).where(EmailToken.user_id == user_id,
                                        EmailToken.purpose == purpose))
