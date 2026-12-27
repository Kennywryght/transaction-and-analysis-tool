"""Full project archive (SRS 8.3). Text is redacted unless the owner asks otherwise (FR-101)."""

import csv
import io
import json
import tempfile
import uuid
import zipfile
from collections.abc import Callable, Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.accounts.models import User
from app.modules.analysis.models import (
    Case,
    CaseLink,
    Code,
    Memo,
    Reference,
    Theme,
    ThemeCode,
)
from app.modules.media import service as media
from app.modules.media.models import Recording
from app.modules.projects import service as projects
from app.modules.reports import service as reports
from app.modules.reports.models import Report
from app.modules.transcription.models import SegmentRow, Transcript
from app.modules.transcription.redaction import redactor


def table(rows: Sequence[Any], skip: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    return [{c.name: getattr(r, c.name) for c in r.__table__.columns if c.name not in skip}
            for r in rows]


def clean_all(value: Any, clean: Callable[[str], str]) -> Any:
    if isinstance(value, str):
        return clean(value)
    if isinstance(value, list):
        return [clean_all(v, clean) for v in value]
    if isinstance(value, dict):
        return {k: clean_all(v, clean) for k, v in value.items()}
    return value


def to_csv(rows: list[dict[str, Any]]) -> bytes:
    def safe(value: Any) -> Any:  # FR-105: no spreadsheet formulas
        risky = isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r"))
        return f"'{value}" if risky else value

    out = io.StringIO()
    if rows:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({k: safe(v) for k, v in row.items()} for row in rows)
    return out.getvalue().encode("utf-8-sig")


def archive(db: Session, user: User, pid: uuid.UUID, original: bool) -> str:
    project, _ = projects.require(db, user, pid, ("owner",))
    recordings = db.scalars(select(Recording).where(
        Recording.project_id == pid, Recording.format.is_not(None))).all()
    transcripts = db.scalars(select(Transcript).join(Recording)
                             .where(Recording.project_id == pid)).all()
    ids = [t.id for t in transcripts]
    codes = db.scalars(select(Code).where(Code.project_id == pid)).all()
    themes = db.scalars(select(Theme).where(Theme.project_id == pid)).all()
    data: dict[str, Any] = {
        "project": table([project])[0],
        "recordings": table(recordings, ("consent_by",)),
        "transcripts": table(transcripts, () if original else ("original",)),
        "segments": table(db.scalars(select(SegmentRow).where(
            SegmentRow.transcript_id.in_(ids))).all(), () if original else ("original_text",)),
        "codes": table(codes),
        "cases": table(db.scalars(select(Case).where(Case.project_id == pid)).all()),
        "case_links": table(db.scalars(select(CaseLink).join(Case)
                                       .where(Case.project_id == pid)).all()),
        "coded_passages": table(db.scalars(select(Reference).where(
            Reference.transcript_id.in_(ids))).all(), ("coder_id",)),
        "themes": table(themes),
        "theme_codes": table(db.scalars(select(ThemeCode).where(
            ThemeCode.theme_id.in_([t.id for t in themes]))).all()),
        "memos": table(db.scalars(select(Memo).where(Memo.project_id == pid)).all(),
                       ("author_id",)),
    }
    if not original:
        data = clean_all(data, redactor(db, pid))
    handle = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    with handle, zipfile.ZipFile(handle, "w", zipfile.ZIP_DEFLATED) as zipped:
        zipped.writestr("project.json", json.dumps(data, default=str, ensure_ascii=False))
        for name in ("codes", "segments", "coded_passages", "memos"):
            zipped.writestr(f"tables/{name}.csv", to_csv(data[name]))
        for report in db.scalars(select(Report).where(Report.project_id == pid)):
            zipped.writestr(f"reports/{report.id}.docx", reports.export(db, user, pid, report.id))
        for r in recordings:  # audio cannot be redacted
            zipped.write(media.folder(r) / "audio", f"audio/{r.id}.{r.format}")
    return handle.name
