import uuid
from typing import Any

from fastapi import APIRouter, Response

from app.modules.accounts.router import Db
from app.modules.analysis.router import Me
from app.modules.reports import service

router = APIRouter(prefix="/projects/{pid}", tags=["reports"])
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@router.get("/frequency")
def frequency(pid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return service.frequency(db, me, pid)


@router.get("/reports")
def listing(pid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return service.listing(db, me, pid)


@router.post("/reports", status_code=201)
def create(pid: uuid.UUID, body: service.ReportIn, db: Db, me: Me) -> dict[str, Any]:
    return service.create(db, me, pid, body)


@router.get("/reports/{rid}")
def read(pid: uuid.UUID, rid: uuid.UUID, db: Db, me: Me) -> dict[str, Any]:
    return service.read(db, me, pid, rid)


@router.put("/reports/{rid}", status_code=204)
def update(pid: uuid.UUID, rid: uuid.UUID, body: service.ReportUpdate, db: Db, me: Me) -> None:
    service.update(db, me, pid, rid, body)


@router.post("/reports/{rid}/approve", status_code=204)
def approve(pid: uuid.UUID, rid: uuid.UUID, db: Db, me: Me) -> None:
    service.approve(db, me, pid, rid)


@router.get("/reports/{rid}/export.docx")
def export(pid: uuid.UUID, rid: uuid.UUID, db: Db, me: Me) -> Response:
    return Response(service.export(db, me, pid, rid), media_type=DOCX,
                    headers={"Content-Disposition": 'attachment; filename="report.docx"'})


@router.get("/reports/{rid}/export.pdf")
def export_pdf(pid: uuid.UUID, rid: uuid.UUID, db: Db, me: Me) -> Response:
    return Response(service.export_pdf(db, me, pid, rid), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="report.pdf"'})
