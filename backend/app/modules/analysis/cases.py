import uuid
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from app.core.errors import AppError
from app.modules.accounts.router import Db
from app.modules.analysis.models import Case, CaseLink
from app.modules.analysis.router import Me
from app.modules.media.models import Recording
from app.modules.projects import service as projects

router = APIRouter(prefix="/projects/{pid}/cases", tags=["cases"])
EDITORS = ("owner", "analyst")


class Link(BaseModel):
    recording_id: uuid.UUID
    speaker: str = Field("", max_length=100)


class CaseIn(BaseModel):
    pseudonym: str = Field(min_length=1, max_length=80)
    attributes: dict[str, str] = Field(default={}, max_length=30)
    links: list[Link] = Field(default=[], max_length=200)


@router.get("")
def listing(pid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    projects.require(db, me, pid, EDITORS)
    rows = db.scalars(select(Case).where(Case.project_id == pid).order_by(Case.pseudonym))
    return [{"id": c.id, "pseudonym": c.pseudonym, "attributes": c.attributes,
             "links": [{"recording_id": x.recording_id, "speaker": x.speaker} for x in db.scalars(
                 select(CaseLink).where(CaseLink.case_id == c.id))]} for c in rows]


def save(db: Db, me: Me, pid: uuid.UUID, body: CaseIn, cid: uuid.UUID | None) -> None:
    projects.require(db, me, pid, EDITORS, writable=True)
    case = db.get(Case, cid) if cid else Case(id=uuid.uuid4(), project_id=pid)
    if case is None or case.project_id != pid:
        raise AppError(404, "not_found", "Case not found.")
    taken = db.scalar(select(Case.id).where(
        Case.project_id == pid, Case.pseudonym == body.pseudonym, Case.id != case.id))
    if taken:
        raise AppError(409, "exists", "That pseudonym is already used.")
    mine = set(db.scalars(select(Recording.id).where(Recording.project_id == pid)))
    if any(link.recording_id not in mine for link in body.links):
        raise AppError(422, "bad_link", "Recording not found in this project.")
    case.pseudonym, case.attributes = body.pseudonym, body.attributes
    db.add(case)
    db.flush()
    db.execute(delete(CaseLink).where(CaseLink.case_id == case.id))
    unique = {(x.recording_id, x.speaker.strip()) for x in body.links}
    db.add_all(CaseLink(case_id=case.id, recording_id=r, speaker=s) for r, s in unique)
    db.commit()


@router.post("", status_code=201)
def create(pid: uuid.UUID, body: CaseIn, db: Db, me: Me) -> None:
    save(db, me, pid, body, None)


@router.put("/{cid}", status_code=204)
def update(pid: uuid.UUID, cid: uuid.UUID, body: CaseIn, db: Db, me: Me) -> None:
    save(db, me, pid, body, cid)
