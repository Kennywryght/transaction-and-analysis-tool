import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.modules.accounts.models import User
from app.modules.accounts.router import Db, current_user
from app.modules.analysis import service

router = APIRouter(tags=["analysis"])
Me = Annotated[User, Depends(current_user)]
CODES = "/projects/{pid}/codes"


@router.get(CODES)
def codes(pid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return service.codes(db, me, pid)


@router.post(CODES, status_code=201)
def create(pid: uuid.UUID, body: service.CodeIn, db: Db, me: Me) -> dict[str, Any]:
    return service.save(db, me, pid, body)


@router.put(CODES + "/{cid}")
def update(pid: uuid.UUID, cid: uuid.UUID, body: service.CodeIn, db: Db,
           me: Me) -> dict[str, Any]:
    return service.save(db, me, pid, body, cid)


@router.delete(CODES + "/{cid}", status_code=204)
def delete(pid: uuid.UUID, cid: uuid.UUID, db: Db, me: Me) -> None:
    service.set_deleted(db, me, pid, cid, True)


@router.post(CODES + "/{cid}/restore", status_code=204)
def restore(pid: uuid.UUID, cid: uuid.UUID, db: Db, me: Me) -> None:
    service.set_deleted(db, me, pid, cid, False)


@router.post(CODES + "/{cid}/merge/{into}", status_code=204)
def merge(pid: uuid.UUID, cid: uuid.UUID, into: uuid.UUID, db: Db, me: Me) -> None:
    service.merge(db, me, pid, cid, into)


@router.get(CODES + "/{cid}/passages")
def passages(pid: uuid.UUID, cid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return service.passages(db, me, pid, cid)


@router.get("/transcripts/{tid}/references")
def references(tid: uuid.UUID, db: Db, me: Me) -> dict[str, Any]:
    return service.for_transcript(db, me, tid)


@router.post("/coding-references", status_code=201)
def apply(body: service.ReferenceIn, db: Db, me: Me) -> None:
    service.apply(db, me, body)


@router.delete("/coding-references/{rid}", status_code=204)
def unapply(rid: uuid.UUID, db: Db, me: Me) -> None:
    service.unapply(db, me, rid)
