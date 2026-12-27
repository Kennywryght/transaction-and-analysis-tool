"""Transcript correction (FR-051 to FR-054, FR-059)."""

import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.accounts.models import User
from app.modules.analysis.anchors import reanchor
from app.modules.media import service as media
from app.modules.transcription.models import SegmentRow, SegmentVersion, Transcript


class Versioned(BaseModel):
    version: int


class EditIn(Versioned):
    text: str = Field(max_length=20000)
    speaker: str = Field(min_length=1, max_length=100)


class SplitIn(Versioned):
    offset: int = Field(gt=0)


class MergeIn(Versioned):
    next_version: int


class SpeakerIn(BaseModel):
    old: str
    new: str = Field(min_length=1, max_length=100)


class StatusIn(BaseModel):
    status: Literal["draft", "in_review", "reviewed"]


def open_transcript(db: Session, user: User, tid: uuid.UUID) -> Transcript:
    transcript = db.get(Transcript, tid)
    if transcript is None:
        raise AppError(404, "not_found", "Transcript not found.")
    media.get(db, user, transcript.recording_id, writable=True)  # permission and lock
    return transcript


def segment(db: Session, transcript: Transcript, sid: uuid.UUID, version: int) -> SegmentRow:
    row = db.get(SegmentRow, sid)
    if row is None or row.transcript_id != transcript.id:
        raise AppError(404, "not_found", "Segment not found.")
    if row.version != version:
        raise AppError(409, "stale", "This segment was changed elsewhere. Copy your text, "
                                     "then reload.")
    return row


def remember(db: Session, user: User, transcript: Transcript, row: SegmentRow) -> None:
    db.add(SegmentVersion(transcript_id=transcript.id, segment_id=row.id, speaker=row.speaker,
                          text=row.text, editor_id=user.id, changed_at=datetime.now(UTC)))
    row.version += 1
    if transcript.review_status == "reviewed":
        transcript.review_status = "in_review"


def edit(db: Session, user: User, tid: uuid.UUID, sid: uuid.UUID, data: EditIn) -> int:
    transcript = open_transcript(db, user, tid)
    row = segment(db, transcript, sid, data.version)
    if (row.text, row.speaker) != (data.text, data.speaker):
        remember(db, user, transcript, row)
        row.text, row.speaker = data.text, data.speaker
        reanchor(db, tid)
        db.commit()
    return row.version


def split(db: Session, user: User, tid: uuid.UUID, sid: uuid.UUID, data: SplitIn) -> None:
    transcript = open_transcript(db, user, tid)
    row = segment(db, transcript, sid, data.version)
    if data.offset >= len(row.text):
        raise AppError(422, "bad_offset", "Place the cursor inside the text.")
    # No word timings yet, so the split time is estimated from the text position.
    middle = row.start_ms + (row.end_ms - row.start_ms) * data.offset // len(row.text)
    remember(db, user, transcript, row)
    db.add(SegmentRow(transcript_id=tid, start_ms=middle, end_ms=row.end_ms, speaker=row.speaker,
                      text=row.text[data.offset:].strip(), original_text="", confidence=None))
    row.text, row.end_ms = row.text[:data.offset].strip(), middle
    reanchor(db, tid)
    db.commit()


def merge(db: Session, user: User, tid: uuid.UUID, sid: uuid.UUID, data: MergeIn) -> None:
    transcript = open_transcript(db, user, tid)
    row = segment(db, transcript, sid, data.version)
    after = db.scalar(select(SegmentRow).where(
        SegmentRow.transcript_id == tid, SegmentRow.start_ms > row.start_ms)
        .order_by(SegmentRow.start_ms).limit(1))
    if after is None:
        raise AppError(422, "last", "There is no following segment.")
    segment(db, transcript, after.id, data.next_version)
    remember(db, user, transcript, row)
    remember(db, user, transcript, after)
    row.text, row.end_ms = f"{row.text} {after.text}".strip(), after.end_ms
    db.delete(after)
    reanchor(db, tid)
    db.commit()


def rename(db: Session, user: User, tid: uuid.UUID, data: SpeakerIn) -> None:
    transcript = open_transcript(db, user, tid)
    for row in db.scalars(select(SegmentRow).where(
            SegmentRow.transcript_id == tid, SegmentRow.speaker == data.old)):
        remember(db, user, transcript, row)
        row.speaker = data.new
    db.commit()


def set_status(db: Session, user: User, tid: uuid.UUID, data: StatusIn) -> None:
    open_transcript(db, user, tid).review_status = data.status
    db.commit()


def history(db: Session, user: User, tid: uuid.UUID, sid: uuid.UUID) -> list[dict[str, Any]]:
    transcript = db.get(Transcript, tid)
    if transcript is None:
        raise AppError(404, "not_found", "Transcript not found.")
    media.get(db, user, transcript.recording_id)
    query = select(SegmentVersion).where(
        SegmentVersion.transcript_id == tid, SegmentVersion.segment_id == sid)
    return [{"speaker": v.speaker, "text": v.text, "changed_at": v.changed_at}
            for v in db.scalars(query.order_by(SegmentVersion.changed_at.desc()))]
