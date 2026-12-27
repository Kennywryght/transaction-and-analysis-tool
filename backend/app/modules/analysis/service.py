import uuid
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.accounts.models import User
from app.modules.analysis.anchors import place
from app.modules.analysis.models import Code, Reference
from app.modules.media import service as media
from app.modules.media.models import Recording
from app.modules.projects import service as projects
from app.modules.transcription.models import SegmentRow, Transcript

EDITORS = ("owner", "analyst")


class CodeIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    parent_id: uuid.UUID | None = None
    colour: str = Field("#0b7678", pattern="^#[0-9a-fA-F]{6}$")
    definition: str = Field("", max_length=2000)
    inclusion: str = Field("", max_length=2000)
    exclusion: str = Field("", max_length=2000)
    example: str = Field("", max_length=2000)


class ReferenceIn(BaseModel):
    transcript_id: uuid.UUID
    segment_id: uuid.UUID
    code_id: uuid.UUID
    start: int = Field(ge=0)
    end: int = Field(gt=0)


def view(row: Code | Reference) -> dict[str, Any]:
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def codes(db: Session, user: User, pid: uuid.UUID) -> list[dict[str, Any]]:
    projects.require(db, user, pid, EDITORS)
    query = (select(Code, func.count(Reference.id)).outerjoin(Reference)
             .where(Code.project_id == pid).group_by(Code.id).order_by(Code.name))
    return [{**view(c), "count": n} for c, n in db.execute(query)]


def code(db: Session, user: User, pid: uuid.UUID, cid: uuid.UUID) -> Code:
    projects.require(db, user, pid, EDITORS, writable=True)
    row = db.get(Code, cid)
    if row is None or row.project_id != pid:
        raise AppError(404, "not_found", "Code not found.")
    return row


def save(db: Session, user: User, pid: uuid.UUID, data: CodeIn,
         cid: uuid.UUID | None = None) -> dict[str, Any]:
    projects.require(db, user, pid, EDITORS, writable=True)
    live = {c.id: c for c in db.scalars(select(Code).where(
        Code.project_id == pid, Code.deleted_at.is_(None)))}
    if any(c.name.casefold() == data.name.casefold() and c.id != cid for c in live.values()):
        raise AppError(409, "exists", "A code with that name already exists.")
    parent = data.parent_id
    while parent:
        if parent == cid or parent not in live:
            raise AppError(422, "bad_parent", "That parent code is not allowed.")
        parent = live[parent].parent_id
    row = code(db, user, pid, cid) if cid else Code(id=uuid.uuid4(), project_id=pid)
    for key, value in data.model_dump().items():
        setattr(row, key, value)
    db.add(row)
    db.commit()
    return view(row)


def set_deleted(db: Session, user: User, pid: uuid.UUID, cid: uuid.UUID, deleted: bool) -> None:
    row = code(db, user, pid, cid)
    row.deleted_at = datetime.now(UTC) if deleted else None
    if not deleted:  # also undoes a merge
        for ref in db.scalars(select(Reference).where(Reference.merged_from == cid)):
            ref.code_id, ref.merged_from = cid, None
    db.commit()


def merge(db: Session, user: User, pid: uuid.UUID, cid: uuid.UUID, into: uuid.UUID) -> None:
    source, target = code(db, user, pid, cid), code(db, user, pid, into)
    if source.id == target.id or source.deleted_at or target.deleted_at:
        raise AppError(422, "bad_merge", "Choose two different codes.")
    for ref in db.scalars(select(Reference).where(Reference.code_id == cid)):
        ref.code_id, ref.merged_from = into, cid
    source.deleted_at = datetime.now(UTC)
    db.commit()


def transcript(db: Session, user: User, tid: uuid.UUID, *, writable: bool = False) -> Recording:
    row = db.get(Transcript, tid)
    if row is None:
        raise AppError(404, "not_found", "Transcript not found.")
    return media.get(db, user, row.recording_id, writable=writable)


def apply(db: Session, user: User, data: ReferenceIn) -> None:
    recording = transcript(db, user, data.transcript_id, writable=True)
    target = code(db, user, recording.project_id, data.code_id)
    segment = db.get(SegmentRow, data.segment_id)
    if (target.deleted_at or segment is None or segment.transcript_id != data.transcript_id
            or not data.start < data.end <= len(segment.text)):
        raise AppError(422, "bad_passage", "Reload and select the passage again.")
    ref = Reference(code_id=target.id, transcript_id=data.transcript_id, coder_id=user.id,
                    created_at=datetime.now(UTC), quote=segment.text[data.start:data.end])
    place(ref, segment, data.start)
    db.add(ref)
    db.commit()


def unapply(db: Session, user: User, rid: uuid.UUID) -> None:
    ref = db.get(Reference, rid)
    if ref is None:
        raise AppError(404, "not_found", "Coding not found.")
    transcript(db, user, ref.transcript_id, writable=True)
    db.delete(ref)
    db.commit()


def for_transcript(db: Session, user: User, tid: uuid.UUID) -> dict[str, Any]:
    pid = transcript(db, user, tid).project_id
    query = select(Reference).where(Reference.transcript_id == tid)
    return {"project_id": pid, "codes": codes(db, user, pid),
            "references": [view(r) for r in db.scalars(query)]}


def passages(db: Session, user: User, pid: uuid.UUID, cid: uuid.UUID) -> list[dict[str, Any]]:
    projects.require(db, user, pid, EDITORS)
    query = (select(Reference, Recording.id, Recording.title).join(Code)
             .join(Transcript, Transcript.id == Reference.transcript_id)
             .join(Recording, Recording.id == Transcript.recording_id)
             .where(Code.project_id == pid, Code.id == cid))
    return [{**view(r), "recording_id": i, "title": t} for r, i, t in db.execute(query)]
