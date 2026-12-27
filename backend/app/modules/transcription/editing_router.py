import uuid
from typing import Any

from fastapi import APIRouter

from app.modules.accounts.router import Db
from app.modules.transcription import editing
from app.modules.transcription.router import Me

router = APIRouter(prefix="/transcripts/{tid}", tags=["transcripts"])


@router.patch("/segments/{sid}")
def edit(tid: uuid.UUID, sid: uuid.UUID, body: editing.EditIn, db: Db, me: Me) -> dict[str, int]:
    return {"version": editing.edit(db, me, tid, sid, body)}


@router.post("/segments/{sid}/split", status_code=204)
def split(tid: uuid.UUID, sid: uuid.UUID, body: editing.SplitIn, db: Db, me: Me) -> None:
    editing.split(db, me, tid, sid, body)


@router.post("/segments/{sid}/merge-next", status_code=204)
def merge(tid: uuid.UUID, sid: uuid.UUID, body: editing.MergeIn, db: Db, me: Me) -> None:
    editing.merge(db, me, tid, sid, body)


@router.get("/segments/{sid}/history")
def history(tid: uuid.UUID, sid: uuid.UUID, db: Db, me: Me) -> list[dict[str, Any]]:
    return editing.history(db, me, tid, sid)


@router.post("/speakers", status_code=204)
def rename(tid: uuid.UUID, body: editing.SpeakerIn, db: Db, me: Me) -> None:
    editing.rename(db, me, tid, body)


@router.put("/status", status_code=204)
def status(tid: uuid.UUID, body: editing.StatusIn, db: Db, me: Me) -> None:
    editing.set_status(db, me, tid, body)
