import os
import uuid

from fastapi import APIRouter
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.modules.accounts.router import Db
from app.modules.analysis.router import Me
from app.modules.exports import service

router = APIRouter(tags=["exports"])


@router.get("/projects/{pid}/export.zip")
def archive(pid: uuid.UUID, db: Db, me: Me, original: bool = False) -> FileResponse:
    path = service.archive(db, me, pid, original)
    return FileResponse(path, media_type="application/zip", filename="project-archive.zip",
                        background=BackgroundTask(os.remove, path))
