import uuid
from datetime import UTC, datetime
from typing import Annotated, Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.core.errors import AppError
from app.modules.accounts import repository as accounts
from app.modules.accounts import service as auth
from app.modules.accounts.models import User
from app.modules.accounts.router import Db, current_user
from app.modules.admin import usage
from app.modules.projects.models import Member, Project

router = APIRouter(tags=["account and administration"])
Me = Annotated[User, Depends(current_user)]


class Profile(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    language: str = Field(pattern="^(en|ny)$")
    timezone: str = Field(max_length=64)


class Confirm(BaseModel):
    password: str = Field(max_length=128)


class AccountUpdate(BaseModel):
    disabled: bool
    is_admin: bool = False
    storage_limit_mb: int | None = Field(None, ge=0)
    minute_limit: int | None = Field(None, ge=0)


@router.patch("/account", status_code=204)
def profile(body: Profile, db: Db, me: Me) -> None:
    try:
        ZoneInfo(body.timezone)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise AppError(422, "bad_timezone", "Unknown time zone.") from error
    me.name, me.language, me.timezone = body.name, body.language, body.timezone
    db.commit()


@router.get("/account/usage")
def my_usage(db: Db, me: Me) -> dict[str, float | int | None]:
    return usage.used(db, me)


@router.post("/account/delete", status_code=204)
def delete_account(body: Confirm, db: Db, me: Me) -> None:
    """FR-008: access ends now; owned projects enter their 30 day recovery period."""
    try:
        auth.hasher.verify(me.password_hash, body.password)
    except VerifyMismatchError as error:
        raise AppError(403, "wrong_password", "That password is not correct.") from error
    now = datetime.now(UTC)
    owned = select(Member.project_id).where(Member.user_id == me.id, Member.role == "owner")
    for project in db.scalars(select(Project).where(
            Project.id.in_(owned), Project.deleted_at.is_(None))):
        project.deleted_at = now
    me.disabled_at = me.deletion_requested_at = now
    accounts.delete_sessions(db, me.id)
    db.commit()


def require_admin(me: User) -> None:
    if not me.is_admin:
        raise AppError(403, "forbidden", "Administrators only.")


@router.get("/admin/users")
def users(db: Db, me: Me) -> list[dict[str, Any]]:
    require_admin(me)  # account details only, never project content
    return [{"id": u.id, "name": u.name, "email": u.email, "disabled": bool(u.disabled_at),
             "is_admin": u.is_admin,
             "deletion_requested_at": u.deletion_requested_at, **usage.used(db, u)}
            for u in db.scalars(select(User).order_by(User.email))]


@router.patch("/admin/users/{uid}", status_code=204)
def update_user(uid: uuid.UUID, body: AccountUpdate, db: Db, me: Me) -> None:
    require_admin(me)
    user = db.get(User, uid)
    if user is None:
        raise AppError(404, "not_found", "User not found.")
    if user.id == me.id and (body.disabled or not body.is_admin):
        raise AppError(409, "not_allowed", "You cannot disable or demote your own account.")
    user.is_admin = body.is_admin
    user.storage_limit_mb, user.minute_limit = body.storage_limit_mb, body.minute_limit
    if body.disabled:
        user.disabled_at = user.disabled_at or datetime.now(UTC)
        accounts.delete_sessions(db, user.id)
    else:
        user.disabled_at = user.deletion_requested_at = None
    db.commit()
