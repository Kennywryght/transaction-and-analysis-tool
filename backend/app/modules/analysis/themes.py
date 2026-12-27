"""Themes (FR-075, FR-076), memos (FR-073) and search (FR-079 to FR-081)."""

import uuid
from datetime import UTC, date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.accounts.models import User
from app.modules.analysis.models import Code, Memo, Reference, Theme, ThemeCode
from app.modules.analysis.service import EDITORS, view
from app.modules.media.models import Recording
from app.modules.projects import service as projects
from app.modules.transcription.models import SegmentRow, Transcript


class ThemeIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field("", max_length=5000)
    code_ids: list[uuid.UUID] = Field(default=[], max_length=200)


class MemoIn(BaseModel):
    target_type: Literal["project", "recording", "code", "theme", "segment"] = "project"
    target_id: uuid.UUID | None = None
    body: str = Field(min_length=1, max_length=10000)


def access(db: Session, user: User, pid: uuid.UUID, *, writable: bool = False) -> None:
    projects.require(db, user, pid, EDITORS, writable=writable)


def get_theme(db: Session, pid: uuid.UUID, tid: uuid.UUID) -> Theme:
    theme = db.get(Theme, tid)
    if theme is None or theme.project_id != pid:
        raise AppError(404, "not_found", "Theme not found.")
    return theme


def themes(db: Session, user: User, pid: uuid.UUID) -> list[dict[str, Any]]:
    access(db, user, pid)
    query = select(Theme).where(Theme.project_id == pid).order_by(Theme.name)
    return [{**view_theme(t), "code_ids": list(db.scalars(
        select(ThemeCode.code_id).where(ThemeCode.theme_id == t.id)))} for t in db.scalars(query)]


def view_theme(theme: Theme) -> dict[str, Any]:
    return {"id": theme.id, "name": theme.name, "description": theme.description}


def save_theme(db: Session, user: User, pid: uuid.UUID, data: ThemeIn,
               tid: uuid.UUID | None = None) -> dict[str, Any]:
    access(db, user, pid, writable=True)
    allowed = set(db.scalars(select(Code.id).where(
        Code.project_id == pid, Code.deleted_at.is_(None))))
    theme = get_theme(db, pid, tid) if tid else Theme(id=uuid.uuid4(), project_id=pid)
    theme.name, theme.description = data.name, data.description
    db.add(theme)
    db.flush()
    db.execute(delete(ThemeCode).where(ThemeCode.theme_id == theme.id))
    db.add_all(ThemeCode(theme_id=theme.id, code_id=c) for c in set(data.code_ids) & allowed)
    db.commit()
    return view_theme(theme)


def remove_theme(db: Session, user: User, pid: uuid.UUID, tid: uuid.UUID) -> None:
    access(db, user, pid, writable=True)
    theme = get_theme(db, pid, tid)
    db.execute(delete(ThemeCode).where(ThemeCode.theme_id == tid))
    db.execute(delete(Memo).where(Memo.target_id == tid))
    db.delete(theme)
    db.commit()


def theme_passages(db: Session, user: User, pid: uuid.UUID,
                   tid: uuid.UUID) -> list[dict[str, Any]]:
    access(db, user, pid)
    get_theme(db, pid, tid)
    query = (select(Reference, Code.name, Recording.id, Recording.title)
             .join(Code, Code.id == Reference.code_id)
             .join(ThemeCode, ThemeCode.code_id == Code.id)
             .join(Transcript, Transcript.id == Reference.transcript_id)
             .join(Recording, Recording.id == Transcript.recording_id)
             .where(ThemeCode.theme_id == tid, Code.deleted_at.is_(None))
             .order_by(Recording.title, Reference.start_ms))
    return [{**view(r), "code": c, "recording_id": i, "title": t}
            for r, c, i, t in db.execute(query)]


def add_memo(db: Session, user: User, pid: uuid.UUID, data: MemoIn) -> None:
    access(db, user, pid, writable=True)
    if data.target_type != "project":
        owner: uuid.UUID | None = None
        if data.target_type == "segment":
            owner = db.scalar(select(Recording.project_id).join(
                Transcript, Transcript.recording_id == Recording.id).join(
                SegmentRow, SegmentRow.transcript_id == Transcript.id)
                .where(SegmentRow.id == data.target_id))
        else:
            queries = {
                "recording": select(Recording.project_id).where(Recording.id == data.target_id),
                "code": select(Code.project_id).where(Code.id == data.target_id),
                "theme": select(Theme.project_id).where(Theme.id == data.target_id),
            }
            owner = db.scalar(queries[data.target_type])
        if owner != pid:
            raise AppError(404, "not_found", "Memo target not found.")
    db.add(Memo(project_id=pid, author_id=user.id, created_at=datetime.now(UTC),
                **data.model_dump()))
    db.commit()


def memos(db: Session, user: User, pid: uuid.UUID) -> list[dict[str, Any]]:
    access(db, user, pid)
    query = select(Memo).where(Memo.project_id == pid).order_by(Memo.created_at.desc())
    return [view_memo(m) for m in db.scalars(query)]


def view_memo(memo: Memo) -> dict[str, Any]:
    return {c.name: getattr(memo, c.name) for c in Memo.__table__.columns}


def remove_memo(db: Session, user: User, pid: uuid.UUID, mid: uuid.UUID) -> None:
    access(db, user, pid, writable=True)
    memo = db.get(Memo, mid)
    if memo and memo.project_id == pid:
        db.delete(memo)
        db.commit()


def search(db: Session, user: User, pid: uuid.UUID, q: str, code_id: uuid.UUID | None,
           language: str | None, since: date | None, until: date | None) -> list[dict[str, Any]]:
    access(db, user, pid)
    query = (select(SegmentRow, Recording.id, Recording.title)
             .join(Transcript, Transcript.id == SegmentRow.transcript_id)
             .join(Recording, Recording.id == Transcript.recording_id)
             .where(Recording.project_id == pid,
                    SegmentRow.text.icontains(q, autoescape=True)))
    if code_id:
        query = query.where(SegmentRow.id.in_(
            select(Reference.segment_id).where(Reference.code_id == code_id)))
    if language:
        query = query.where(Recording.language == language)
    if since:
        query = query.where(Recording.recorded_on >= since)
    if until:
        query = query.where(Recording.recorded_on <= until)
    rows = db.execute(query.order_by(Recording.title, SegmentRow.start_ms).limit(100))
    return [{"id": s.id, "text": s.text, "speaker": s.speaker, "start_ms": s.start_ms,
             "recording_id": i, "title": t} for s, i, t in rows]
