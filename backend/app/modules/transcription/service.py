import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.modules.accounts.models import User
from app.modules.admin import usage
from app.modules.media import service as media
from app.modules.media.models import Recording
from app.modules.transcription.models import Job, SegmentRow, Transcript
from app.modules.transcription.provider import TemporaryProviderError, provider

ACTIVE = ("queued", "submitted", "processing")


class StillProcessing(Exception):
    pass


def latest_job(db: Session, rid: uuid.UUID) -> Job | None:
    query = select(Job).where(Job.recording_id == rid).order_by(Job.created_at.desc())
    return db.scalar(query.limit(1))


def request(db: Session, user: User, rid: uuid.UUID) -> None:
    """Starts only on an explicit user action (FR-036)."""
    recording = media.get(db, user, rid, writable=True)  # locks the row
    job = latest_job(db, rid)
    if recording.format is None:
        raise AppError(409, "not_ready", "The upload is not complete.")
    if job and job.status in (*ACTIVE, "completed"):
        raise AppError(409, "exists", "This recording already has a job or transcript.")
    usage.check_minutes(db, user)
    job = Job(id=uuid.uuid4(), recording_id=rid, status="queued", requested_by=user.id,
              created_at=datetime.now(UTC))
    db.add(job)
    db.commit()
    if get_settings().run_jobs_inline:
        try:
            run(db, job.id)
        except (TemporaryProviderError, StillProcessing):
            fail(db, job.id, "The speech provider is not available. Try again.")
    else:
        from app.worker import transcribe

        try:
            transcribe.delay(str(job.id))
        except Exception:
            fail(db, job.id, "The job queue is not available. Try again.")


def fail(db: Session, job_id: uuid.UUID, message: str) -> None:
    job = db.get_one(Job, job_id)
    job.status, job.error = "failed", message
    db.commit()


def run(db: Session, job_id: uuid.UUID) -> None:
    """Safe to repeat: the stored provider job ID prevents a second submission (FR-041)."""
    job = db.get_one(Job, job_id, with_for_update=True)
    if job.status not in ACTIVE:
        return
    recording = db.get_one(Recording, job.recording_id)
    if job.provider_job_id is None:
        job.provider_job_id = provider.submit(
            str(media.folder(recording) / "audio"), recording.language, recording.speakers)
        job.status = "submitted"
        db.commit()
    state = provider.status(job.provider_job_id)
    if state == "processing":
        job.status = "processing"
        db.commit()
        raise StillProcessing
    if state == "failed":
        fail(db, job.id, "The speech provider could not transcribe this audio.")
        return
    segments = provider.result(job.provider_job_id)
    transcript = Transcript(id=uuid.uuid4(), recording_id=recording.id, provider=provider.name,
                            language=recording.language, model=provider.model,
                            original=[asdict(s) for s in segments])
    db.add(transcript)
    db.flush()
    db.add_all(SegmentRow(transcript_id=transcript.id, original_text=s.text, **asdict(s))
               for s in segments)
    job.status = "completed"
    db.commit()


def read(db: Session, user: User, rid: uuid.UUID) -> dict[str, Any]:
    media.get(db, user, rid)
    job = latest_job(db, rid)
    query = (select(SegmentRow).join(Transcript, Transcript.id == SegmentRow.transcript_id)
             .where(Transcript.recording_id == rid).order_by(SegmentRow.start_ms))
    transcript = db.scalar(select(Transcript).where(Transcript.recording_id == rid))
    return {"transcript_id": transcript.id if transcript else None,
            "review_status": transcript.review_status if transcript else None,
            "provider": provider.name, "location": provider.location,
            "status": job.status if job else None, "error": job.error if job else None,
            "segments": [{"id": s.id, "start_ms": s.start_ms, "end_ms": s.end_ms,
                          "speaker": s.speaker,
                          "text": s.text, "version": s.version} for s in db.scalars(query)]}
