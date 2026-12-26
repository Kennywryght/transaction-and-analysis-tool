from fastapi import APIRouter, Response
from pydantic import BaseModel

from app.modules.health import service

router = APIRouter(prefix="/health", tags=["health"])


class Readiness(BaseModel):
    database: bool
    redis: bool


@router.get("")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready(response: Response) -> Readiness:
    result = Readiness(database=service.check_database(), redis=service.check_redis())
    if not (result.database and result.redis):
        response.status_code = 503
    return result
