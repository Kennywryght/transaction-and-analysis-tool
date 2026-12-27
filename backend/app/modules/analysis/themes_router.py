import uuid
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Query

from app.modules.accounts.router import Db
from app.modules.analysis import themes as service
from app.modules.analysis.router import Me

router = APIRouter(prefix="/projects/{pid}", tags=["themes, memos and search"])


@router.get("/themes")
def themes(pid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return service.themes(db, me, pid)


@router.post("/themes", status_code=201)
def create(pid: uuid.UUID, body: service.ThemeIn, db: Db, me: Me) -> dict[str, Any]:
    return service.save_theme(db, me, pid, body)


@router.put("/themes/{tid}")
def update(pid: uuid.UUID, tid: uuid.UUID, body: service.ThemeIn, db: Db,
           me: Me) -> dict[str, Any]:
    return service.save_theme(db, me, pid, body, tid)


@router.delete("/themes/{tid}", status_code=204)
def delete(pid: uuid.UUID, tid: uuid.UUID, db: Db, me: Me) -> None:
    service.remove_theme(db, me, pid, tid)


@router.get("/themes/{tid}/passages")
def passages(pid: uuid.UUID, tid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return service.theme_passages(db, me, pid, tid)


@router.get("/memos")
def memos(pid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return service.memos(db, me, pid)


@router.post("/memos", status_code=201)
def add_memo(pid: uuid.UUID, body: service.MemoIn, db: Db, me: Me) -> None:
    service.add_memo(db, me, pid, body)


@router.delete("/memos/{mid}", status_code=204)
def remove_memo(pid: uuid.UUID, mid: uuid.UUID, db: Db, me: Me) -> None:
    service.remove_memo(db, me, pid, mid)


@router.get("/search")
def search(pid: uuid.UUID, db: Db, me: Me, q: Annotated[str, Query(min_length=2, max_length=100)],
           code_id: uuid.UUID | None = None, language: str | None = None,
           since: date | None = None, until: date | None = None) -> list[dict[str, Any]]:
    return service.search(db, me, pid, q, code_id, language, since, until)
