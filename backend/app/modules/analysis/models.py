import uuid
from datetime import datetime

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, UTCDateTime


class Code(Base):
    __tablename__ = "codes"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("codes.id"))
    name: Mapped[str] = mapped_column(String(80))
    colour: Mapped[str] = mapped_column(String(7))
    definition: Mapped[str]
    inclusion: Mapped[str]
    exclusion: Mapped[str]
    example: Mapped[str]
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class Reference(Base):
    """A coded passage. segment_id has no foreign key, so a merge never deletes coding."""

    __tablename__ = "coding_references"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    code_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("codes.id", ondelete="CASCADE"), index=True)
    merged_from: Mapped[uuid.UUID | None]
    transcript_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("transcripts.id", ondelete="CASCADE"), index=True)
    segment_id: Mapped[uuid.UUID]
    start: Mapped[int]
    end: Mapped[int]
    quote: Mapped[str]
    before: Mapped[str]
    after: Mapped[str]
    start_ms: Mapped[int]
    end_ms: Mapped[int]
    coder_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    flagged: Mapped[bool] = mapped_column(default=False)


class Theme(Base):
    __tablename__ = "themes"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str]


class ThemeCode(Base):
    __tablename__ = "theme_codes"
    theme_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("themes.id", ondelete="CASCADE"), primary_key=True)
    code_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("codes.id", ondelete="CASCADE"), primary_key=True)


class Memo(Base):
    __tablename__ = "memos"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    target_type: Mapped[str] = mapped_column(String(10))
    target_id: Mapped[uuid.UUID | None]
    body: Mapped[str]
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class Case(Base):
    """A participant, household or site, identified only by pseudonym (FR-019)."""

    __tablename__ = "cases"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    pseudonym: Mapped[str] = mapped_column(String(80))
    attributes: Mapped[dict[str, str]] = mapped_column(JSON)


class CaseLink(Base):
    """An empty speaker means the whole recording (FR-021)."""

    __tablename__ = "case_links"
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), primary_key=True)
    recording_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recordings.id", ondelete="CASCADE"), primary_key=True)
    speaker: Mapped[str] = mapped_column(String(100), primary_key=True)
