import io
import re
import uuid
from datetime import UTC, datetime
from typing import Any

from docx import Document
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.accounts.models import User
from app.modules.analysis.models import CaseLink, Code, Reference
from app.modules.media.models import Recording
from app.modules.projects import service as projects
from app.modules.reports import pdf
from app.modules.reports.models import Report
from app.modules.transcription.models import SegmentRow, Transcript
from app.modules.transcription.redaction import redactor

EDITORS = ("owner", "analyst")
TEMPLATE = ["Executive summary", "Background and research questions", "Methods",
            "Findings by theme", "Discussion and recommendations"]


class Section(BaseModel):
    heading: str = Field(min_length=1, max_length=200)
    text: str = Field("", max_length=50000)
    quotes: list[uuid.UUID] = Field(default=[], max_length=100)


class ReportIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class ReportUpdate(ReportIn):
    version: int
    sections: list[Section] = Field(max_length=50)


def get(db: Session, pid: uuid.UUID, rid: uuid.UUID) -> Report:
    report = db.get(Report, rid)
    if report is None or report.project_id != pid:
        raise AppError(404, "not_found", "Report not found.")
    return report


def summary(report: Report) -> dict[str, Any]:
    return {"id": report.id, "title": report.title, "approved_at": report.approved_at}


def listing(db: Session, user: User, pid: uuid.UUID) -> list[dict[str, Any]]:
    _, role = projects.require(db, user, pid, projects.ALL)
    rows = db.scalars(select(Report).where(Report.project_id == pid))
    if role == "viewer":
        return [{**summary(r), "title": r.approved["title"]} for r in rows if r.approved]
    return [summary(r) for r in rows]


def create(db: Session, user: User, pid: uuid.UUID, data: ReportIn) -> dict[str, Any]:
    projects.require(db, user, pid, EDITORS, writable=True)
    report = Report(project_id=pid, title=data.title,
                    sections=[{"heading": h, "text": "", "quotes": []} for h in TEMPLATE])
    db.add(report)
    db.commit()
    return summary(report)


def update(db: Session, user: User, pid: uuid.UUID, rid: uuid.UUID, data: ReportUpdate) -> None:
    projects.require(db, user, pid, EDITORS, writable=True)
    report = get(db, pid, rid)
    if report.version != data.version:
        raise AppError(409, "stale", "The report changed elsewhere. Reload before saving.")
    report.title = data.title
    report.sections = [s.model_dump(mode="json") for s in data.sections]
    report.version += 1
    db.commit()


def render(db: Session, report: Report) -> dict[str, Any]:
    """Resolves quotations and applies redaction to everything shown (FR-095, FR-101)."""
    clean = redactor(db, report.project_id)
    sections = []
    for section in report.sections:
        quotes = []
        for key in section["quotes"]:
            query = (select(Reference, SegmentRow.speaker, Recording.id, Recording.title)
                     .join(Code, Code.id == Reference.code_id)
                     .join(Transcript, Transcript.id == Reference.transcript_id)
                     .join(Recording, Recording.id == Transcript.recording_id)
                     .outerjoin(SegmentRow, SegmentRow.id == Reference.segment_id)
                     .where(Reference.id == uuid.UUID(key), Code.project_id == report.project_id))
            row = db.execute(query).first()
            if row is None or row[0].flagged or row[1] is None:
                quotes.append({"reference_id": key, "problem": True,
                               "text": "Quotation removed or needs review."})
                continue
            ref, speaker, recording_id, title = row
            quotes.append({"reference_id": key, "problem": False, "text": clean(ref.quote),
                           "speaker": clean(speaker), "source": clean(title),
                           "start_ms": ref.start_ms, "recording_id": str(recording_id)})
        sections.append({"heading": clean(section["heading"]), "text": clean(section["text"]),
                         "quotes": quotes})
    return {"title": clean(report.title), "sections": sections}


def read(db: Session, user: User, pid: uuid.UUID, rid: uuid.UUID) -> dict[str, Any]:
    _, role = projects.require(db, user, pid, projects.ALL)
    report = get(db, pid, rid)
    if role == "viewer":
        if not report.approved:
            raise AppError(404, "not_found", "Report not found.")
        return {"role": role, "content": report.approved}
    return {"role": role, "version": report.version, "title": report.title,
            "sections": report.sections, "content": render(db, report),
            "approved_at": report.approved_at}


def approve(db: Session, user: User, pid: uuid.UUID, rid: uuid.UUID) -> None:
    projects.require(db, user, pid, ("owner",), writable=True)
    report = get(db, pid, rid)
    content = render(db, report)
    if any(q["problem"] for s in content["sections"] for q in s["quotes"]):
        raise AppError(409, "bad_quotes", "Fix or remove the quotations that need review.")
    report.approved, report.approved_by = content, user.id
    report.approved_at = datetime.now(UTC)
    db.commit()


def xml_safe(text: str) -> str:
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)


def export_pdf(db: Session, user: User, pid: uuid.UUID, rid: uuid.UUID) -> bytes:
    projects.require(db, user, pid, EDITORS)
    return pdf.build(render(db, get(db, pid, rid)))


def export(db: Session, user: User, pid: uuid.UUID, rid: uuid.UUID) -> bytes:
    projects.require(db, user, pid, EDITORS)
    content = render(db, get(db, pid, rid))
    document = Document()
    properties = document.core_properties  # no identifying metadata
    properties.author = properties.last_modified_by = properties.comments = ""
    document.add_heading(xml_safe(content["title"]), 0)
    for section in content["sections"]:
        document.add_heading(xml_safe(section["heading"]), 1)
        document.add_paragraph(xml_safe(section["text"]))
        for q in section["quotes"]:
            label = "" if q["problem"] else (
                f" ({q['speaker']}, {q['source']}, "
                f"{q['start_ms'] // 60000:02}:{q['start_ms'] // 1000 % 60:02})")
            document.add_paragraph(xml_safe(f"“{q['text']}”{label}"), style="Quote")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def frequency(db: Session, user: User, pid: uuid.UUID) -> list[dict[str, Any]]:
    projects.require(db, user, pid, EDITORS)
    query = (select(Code.id, Code.name, Code.colour, func.count(func.distinct(Reference.id)),
                    func.count(func.distinct(Transcript.recording_id)),
                    func.count(func.distinct(CaseLink.case_id)))
             .join(Reference, Reference.code_id == Code.id)
             .join(Transcript, Transcript.id == Reference.transcript_id)
             .outerjoin(SegmentRow, SegmentRow.id == Reference.segment_id)
             .outerjoin(CaseLink, and_(
                 CaseLink.recording_id == Transcript.recording_id,
                 or_(CaseLink.speaker == "", CaseLink.speaker == SegmentRow.speaker)))
             .where(Code.project_id == pid, Code.deleted_at.is_(None))
             .group_by(Code.id).order_by(func.count(func.distinct(Reference.id)).desc()))
    return [{"id": i, "name": n, "colour": c, "references": r, "recordings": m, "cases": k}
            for i, n, c, r, m, k in db.execute(query)]
