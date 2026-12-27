"""Keeps coding on its quotation after transcript edits (FR-072, SRS 9.3)."""

import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.analysis.models import Reference
from app.modules.transcription.models import SegmentRow

CONTEXT = 30


def place(ref: Reference, segment: SegmentRow, start: int) -> None:
    end = start + len(ref.quote)
    ref.segment_id, ref.start, ref.end = segment.id, start, end
    ref.before = segment.text[max(0, start - CONTEXT):start]
    ref.after = segment.text[end:][:CONTEXT]
    ref.start_ms, ref.end_ms, ref.flagged = segment.start_ms, segment.end_ms, False


def reanchor(db: Session, transcript_id: uuid.UUID) -> None:
    segments = db.scalars(select(SegmentRow).where(
        SegmentRow.transcript_id == transcript_id)).all()
    for ref in db.scalars(select(Reference).where(Reference.transcript_id == transcript_id)):
        near = [s for s in segments if s.start_ms < ref.end_ms and s.end_ms > ref.start_ms]
        found = [(s, m.start()) for s in near
                 for m in re.finditer(f"(?={re.escape(ref.quote)})", s.text)]

        def same_context(item: tuple[SegmentRow, int], ref: Reference = ref) -> bool:
            segment, start = item
            return (segment.text[:start].endswith(ref.before)
                    and segment.text[start + len(ref.quote):].startswith(ref.after))

        unchanged = [f for f in found if f[0].id == ref.segment_id and f[1] == ref.start
                     and same_context(f)]
        best = unchanged or (found if len(found) == 1 else [f for f in found if same_context(f)])
        if len(best) == 1:
            place(ref, *best[0])
        else:
            ref.flagged = True  # never dropped silently
