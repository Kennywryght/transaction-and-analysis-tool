import uuid
from datetime import datetime

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, UTCDateTime


def recording_key(*, unique: bool = False) -> Mapped[uuid.UUID]:
    return mapped_column(ForeignKey("recordings.id", ondelete="CASCADE"),
                         unique=unique, index=not unique)


class Job(Base):
    __tablename__ = "transcription_jobs"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    recording_id: Mapped[uuid.UUID] = recording_key()
    status: Mapped[str] = mapped_column(String(10))
    provider_job_id: Mapped[str | None] = mapped_column(String(200))
    error: Mapped[str | None] = mapped_column(String(200))
    requested_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class Transcript(Base):
    __tablename__ = "transcripts"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    recording_id: Mapped[uuid.UUID] = recording_key(unique=True)
    language: Mapped[str] = mapped_column(String(50))
    provider: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(50))
    review_status: Mapped[str] = mapped_column(String(10), default="draft")
    original: Mapped[list[dict[str, object]]] = mapped_column(JSON)  # FR-053


class SegmentRow(Base):
    __tablename__ = "segments"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    transcript_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("transcripts.id", ondelete="CASCADE"), index=True)
    start_ms: Mapped[int]
    end_ms: Mapped[int]
    speaker: Mapped[str] = mapped_column(String(100))
    text: Mapped[str]
    original_text: Mapped[str]  # machine output, never edited (FR-053)
    confidence: Mapped[float | None]
    version: Mapped[int] = mapped_column(default=1)


class SegmentVersion(Base):
    """Earlier text. No link to the segment row, so history survives a merge."""

    __tablename__ = "segment_versions"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    transcript_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("transcripts.id", ondelete="CASCADE"), index=True)
    segment_id: Mapped[uuid.UUID] = mapped_column(index=True)
    speaker: Mapped[str] = mapped_column(String(100))
    text: Mapped[str]
    editor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    changed_at: Mapped[datetime] = mapped_column(UTCDateTime)


class Redaction(Base):
    """Applies to every transcript in the project, so pseudonyms stay consistent."""

    __tablename__ = "redactions"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    original_encrypted: Mapped[str]
    replacement: Mapped[str] = mapped_column(String(100))
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
