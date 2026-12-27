"""Redaction by replacement at output time (FR-055, FR-101). Transcript text is not altered."""

import re
import uuid
from collections.abc import Callable
from typing import Any

from cryptography.fernet import Fernet
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.modules.accounts.models import User
from app.modules.media import service as media
from app.modules.media.models import Recording
from app.modules.projects import service as projects
from app.modules.transcription.models import Redaction, SegmentRow, Transcript


class RedactionIn(BaseModel):
    original: str = Field(min_length=2, max_length=100)
    replacement: str = Field(min_length=1, max_length=100)


def cipher() -> Fernet:
    key = get_settings().redaction_key
    if not key:
        raise AppError(503, "no_key", "Redaction is not set up: REDACTION_KEY is missing.")
    return Fernet(key)


def locate(db: Session, user: User, tid: uuid.UUID) -> tuple[Transcript, Recording]:
    transcript = db.get(Transcript, tid)
    if transcript is None:
        raise AppError(404, "not_found", "Transcript not found.")
    return transcript, media.get(db, user, transcript.recording_id)


def add(db: Session, user: User, tid: uuid.UUID, data: RedactionIn) -> None:
    _, recording = locate(db, user, tid)
    projects.require(db, user, recording.project_id, ("owner", "analyst"), writable=True)
    db.add(Redaction(project_id=recording.project_id, created_by=user.id,
                     original_encrypted=cipher().encrypt(data.original.strip().encode()).decode(),
                     replacement=data.replacement))
    db.commit()


def pairs(db: Session, project_id: uuid.UUID) -> list[tuple[uuid.UUID, str, str]]:
    rows = db.scalars(select(Redaction).where(Redaction.project_id == project_id)).all()
    if not rows:
        return []
    key = cipher()
    return [(r.id, key.decrypt(r.original_encrypted.encode()).decode(), r.replacement)
            for r in rows]


def records(db: Session, user: User, tid: uuid.UUID) -> list[dict[str, Any]]:
    """The replacement record is for the owner only."""
    _, recording = locate(db, user, tid)
    projects.require(db, user, recording.project_id, ("owner",))
    return [{"id": i, "original": o, "replacement": r}
            for i, o, r in pairs(db, recording.project_id)]


def remove(db: Session, user: User, tid: uuid.UUID, rid: uuid.UUID) -> None:
    _, recording = locate(db, user, tid)
    projects.require(db, user, recording.project_id, ("owner",), writable=True)
    row = db.get(Redaction, rid)
    if row and row.project_id == recording.project_id:
        db.delete(row)
        db.commit()


def redactor(db: Session, project_id: uuid.UUID) -> Callable[[str], str]:
    found = {o.casefold(): r for _, o, r in pairs(db, project_id)}
    if not found:
        return lambda text: text
    # One pass, longest first, so a replacement is never replaced again.
    words = "|".join(re.escape(o) for o in sorted(found, key=len, reverse=True))
    pattern = re.compile(rf"(?<!\w)(?:{words})(?!\w)", re.IGNORECASE)
    return lambda text: pattern.sub(lambda m: found.get(m[0].casefold(), "[redacted]"), text)


def redacted(db: Session, user: User, tid: uuid.UUID) -> tuple[str, list[dict[str, Any]]]:
    _, recording = locate(db, user, tid)
    clean = redactor(db, recording.project_id)
    query = select(SegmentRow).where(SegmentRow.transcript_id == tid)
    return clean(recording.title), [
        {"start_ms": s.start_ms, "speaker": clean(s.speaker), "text": clean(s.text)}
        for s in db.scalars(query.order_by(SegmentRow.start_ms))]
