import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.modules.accounts.models import User
from app.modules.accounts.router import Db, current_user
from app.modules.transcription import service

router = APIRouter(prefix="/recordings/{rid}", tags=["transcription"])
Me = Annotated[User, Depends(current_user)]


@router.post("/transcriptions", status_code=202)
def request(rid: uuid.UUID, db: Db, me: Me) -> None:
    service.request(db, me, rid)


@router.get("/transcription")
def read(rid: uuid.UUID, db: Db, me: Me) -> dict[str, Any]:
    return service.read(db, me, rid)
