import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.modules.accounts.models import User
from app.modules.accounts.router import Db, current_user
from app.modules.projects import service
from app.modules.projects.schemas import InviteIn, MemberOut, ProjectIn, ProjectUpdate, RoleIn

router = APIRouter(prefix="/projects", tags=["projects"])
Me = Annotated[User, Depends(current_user)]


@router.get("")
def list_projects(db: Db, me: Me) -> list[dict[str, Any]]:
    return service.list_projects(db, me)


@router.post("", status_code=201)
def create(body: ProjectIn, db: Db, me: Me) -> dict[str, Any]:
    return service.create(db, me, body)


@router.get("/{pid}")
def read(pid: uuid.UUID, db: Db, me: Me) -> dict[str, Any]:
    return service.view(*service.require(db, me, pid, service.ALL))


@router.patch("/{pid}")
def update(pid: uuid.UUID, body: ProjectUpdate, db: Db, me: Me) -> dict[str, Any]:
    return service.update(db, me, pid, body)


@router.delete("/{pid}", status_code=204)
def delete(pid: uuid.UUID, db: Db, me: Me) -> None:
    service.set_state(db, me, pid, "delete")


@router.post("/{pid}/archive", status_code=204)
def archive(pid: uuid.UUID, db: Db, me: Me) -> None:
    service.set_state(db, me, pid, "archive")


@router.post("/{pid}/restore", status_code=204)
def restore(pid: uuid.UUID, db: Db, me: Me) -> None:
    service.set_state(db, me, pid, "restore")


@router.get("/{pid}/members")
def members(pid: uuid.UUID, db: Db, me: Me) -> list[MemberOut]:
    return service.members(db, me, pid)


@router.post("/{pid}/members", status_code=202)
def invite(pid: uuid.UUID, body: InviteIn, db: Db, me: Me) -> None:
    service.invite(db, me, pid, body)


@router.patch("/{pid}/members/{user_id}", status_code=204)
def change_role(pid: uuid.UUID, user_id: uuid.UUID, body: RoleIn, db: Db, me: Me) -> None:
    service.change_member(db, me, pid, user_id, body.role)


@router.delete("/{pid}/members/{user_id}", status_code=204)
def remove(pid: uuid.UUID, user_id: uuid.UUID, db: Db, me: Me) -> None:
    service.change_member(db, me, pid, user_id, None)


@router.delete("/{pid}/invitations/{email}", status_code=204)
def cancel(pid: uuid.UUID, email: str, db: Db, me: Me) -> None:
    service.cancel_invitation(db, me, pid, email)
