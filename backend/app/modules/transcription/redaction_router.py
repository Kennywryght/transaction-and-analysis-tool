import uuid
from typing import Any

from fastapi import APIRouter, Response

from app.modules.accounts.router import Db
from app.modules.transcription import redaction
from app.modules.transcription.router import Me

router = APIRouter(prefix="/transcripts/{tid}", tags=["redaction"])


@router.get("/redactions")
def records(tid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return redaction.records(db, me, tid)


@router.post("/redactions", status_code=204)
def add(tid: uuid.UUID, body: redaction.RedactionIn, db: Db, me: Me) -> None:
    redaction.add(db, me, tid, body)


@router.delete("/redactions/{rid}", status_code=204)
def remove(tid: uuid.UUID, rid: uuid.UUID, db: Db, me: Me) -> None:
    redaction.remove(db, me, tid, rid)


@router.get("/redacted")
def preview(tid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return redaction.redacted(db, me, tid)[1]


@router.get("/export.txt")
def export(tid: uuid.UUID, db: Db, me: Me) -> Response:
    title, segments = redaction.redacted(db, me, tid)
    lines = [f"[{s['start_ms'] // 60000:02}:{s['start_ms'] // 1000 % 60:02}] "
             f"{s['speaker']}: {s['text']}" for s in segments]
    return Response("\n".join([title, "", *lines]), media_type="text/plain; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="transcript.txt"'})
