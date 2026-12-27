"""Usage and limits (FR-107 to FR-109). Limits block new work, never reading or export."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.accounts.models import User
from app.modules.media.models import Recording
from app.modules.transcription.models import Job, SegmentRow, Transcript


def used(db: Session, user: User) -> dict[str, float | int | None]:
    size = db.scalar(select(func.coalesce(func.sum(Recording.size), 0))
                     .where(Recording.consent_by == user.id)) or 0
    lengths = (select(func.max(SegmentRow.end_ms).label("ms"))
               .join(Transcript, Transcript.id == SegmentRow.transcript_id)
               .join(Job, (Job.recording_id == Transcript.recording_id)
                     & (Job.status == "completed"))
               .where(Job.requested_by == user.id).group_by(Transcript.id).subquery())
    ms = db.scalar(select(func.coalesce(func.sum(lengths.c.ms), 0))) or 0
    return {"storage_mb": round(size / 1048576, 1), "storage_limit_mb": user.storage_limit_mb,
            "minutes": round(ms / 60000, 1), "minute_limit": user.minute_limit}


def check_storage(db: Session, user: User, size: int) -> None:
    now = used(db, user)
    limit = user.storage_limit_mb
    if limit is not None and float(now["storage_mb"] or 0) + size / 1048576 > limit:
        raise AppError(403, "quota", "Your storage limit would be exceeded.")


def check_minutes(db: Session, user: User) -> None:
    limit = user.minute_limit
    if limit is not None and float(used(db, user)["minutes"] or 0) >= limit:
        raise AppError(403, "quota", "Your transcription minutes are used up.")
