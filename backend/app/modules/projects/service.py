import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.accounts.models import User
from app.modules.projects.models import Invitation, Member, Project
from app.modules.projects.schemas import InviteIn, MemberOut, ProjectIn, ProjectUpdate

RECOVERY = timedelta(days=30)
ALL = ("owner", "analyst", "viewer")
OWNER = ("owner",)


def now() -> datetime:
    return datetime.now(UTC)


def claim_invitations(db: Session, user: User) -> None:
    for invite in db.scalars(select(Invitation).where(Invitation.email == user.email)):
        if not db.get(Member, (invite.project_id, user.id)):
            db.add(Member(project_id=invite.project_id, user_id=user.id, role=invite.role))
        db.delete(invite)
    db.commit()


def require(db: Session, user: User, pid: uuid.UUID, roles: tuple[str, ...],
            *, writable: bool = False) -> tuple[Project, str]:
    """The one place that decides project access (NFR-029)."""
    claim_invitations(db, user)
    member = db.get(Member, (pid, user.id))
    project = db.get(Project, pid)
    if not member or not project or (project.deleted_at and member.role != "owner"):
        raise AppError(404, "not_found", "Project not found.")
    if member.role not in roles:
        raise AppError(403, "forbidden", "Your role does not allow this.")
    if writable and (project.archived_at or project.deleted_at):
        raise AppError(409, "read_only", "Restore the project before changing it.")
    return project, member.role


def view(project: Project, role: str) -> dict[str, Any]:
    fields = {c.name: getattr(project, c.name) for c in Project.__table__.columns}
    return {**fields, "role": role}


def list_projects(db: Session, user: User) -> list[dict[str, Any]]:
    claim_invitations(db, user)
    query = (select(Project, Member.role).join(Member, Member.project_id == Project.id)
             .where(Member.user_id == user.id).order_by(Project.updated_at.desc()))
    return [view(p, role) for p, role in db.execute(query)
            if not p.deleted_at or (role == "owner" and p.deleted_at > now() - RECOVERY)]


def create(db: Session, user: User, data: ProjectIn) -> dict[str, Any]:
    project = Project(id=uuid.uuid4(), updated_at=now(), **data.model_dump())
    db.add(project)
    db.flush()
    db.add(Member(project_id=project.id, user_id=user.id, role="owner"))
    db.commit()
    return view(project, "owner")


def update(db: Session, user: User, pid: uuid.UUID, data: ProjectUpdate) -> dict[str, Any]:
    project, role = require(db, user, pid, OWNER, writable=True)
    if project.version != data.version:
        raise AppError(409, "stale", "The project changed. Reload and try again.")
    for key, value in data.model_dump(exclude={"version"}).items():
        setattr(project, key, value)
    project.version += 1
    project.updated_at = now()
    db.commit()
    return view(project, role)


def set_state(db: Session, user: User, pid: uuid.UUID, action: str) -> None:
    project, _ = require(db, user, pid, OWNER)
    if project.deleted_at and project.deleted_at <= now() - RECOVERY:
        raise AppError(404, "not_found", "Project not found.")
    if action == "archive":
        if project.deleted_at:
            raise AppError(409, "read_only", "Restore the project before changing it.")
        project.archived_at = now()
    elif action == "delete":
        project.deleted_at = now()
    else:
        project.archived_at = project.deleted_at = None
    project.updated_at = now()
    db.commit()


def members(db: Session, user: User, pid: uuid.UUID) -> list[MemberOut]:
    require(db, user, pid, OWNER)
    joined = db.execute(select(User.id, User.email, Member.role)
                        .join(Member, Member.user_id == User.id).where(Member.project_id == pid))
    pending = db.scalars(select(Invitation).where(Invitation.project_id == pid))
    return [MemberOut(user_id=i, email=e, role=r) for i, e, r in joined] + [
        MemberOut(user_id=None, email=p.email, role=f"{p.role} (invited)") for p in pending]


def invite(db: Session, user: User, pid: uuid.UUID, data: InviteIn) -> None:
    project, _ = require(db, user, pid, OWNER, writable=True)
    if any(m.user_id and m.email == data.email for m in members(db, user, pid)):
        raise AppError(409, "already_member", "That person is already a member.")
    db.merge(Invitation(project_id=pid, email=data.email, role=data.role))
    project.updated_at = now()
    db.commit()
    logging.getLogger("app.mail").warning("Invitation to a project sent to %s", data.email)


def change_member(db: Session, user: User, pid: uuid.UUID, target: uuid.UUID,
                  role: str | None) -> None:
    project, _ = require(db, user, pid, OWNER, writable=True)
    member = db.get(Member, (pid, target))
    if not member or member.role == "owner":
        raise AppError(409, "not_allowed", "That member cannot be changed.")
    if role:
        member.role = role
    else:
        db.delete(member)
    project.updated_at = now()
    db.commit()


def cancel_invitation(db: Session, user: User, pid: uuid.UUID, email: str) -> None:
    require(db, user, pid, OWNER, writable=True)
    if invitation := db.get(Invitation, (pid, email.lower())):
        db.delete(invitation)
        db.commit()
