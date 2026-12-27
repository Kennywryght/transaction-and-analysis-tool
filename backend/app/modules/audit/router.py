from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from app.core.errors import AppError
from app.modules.accounts.models import User
from app.modules.accounts.router import Db, current_user
from app.modules.audit.models import AuditEntry

router = APIRouter(prefix="/admin", tags=["administration"])


@router.get("/audit")
def audit(db: Db, me: Annotated[User, Depends(current_user)],
          limit: Annotated[int, Query(ge=1, le=200)] = 50, offset: int = 0) -> list[dict[str, Any]]:
    if not me.is_admin:
        raise AppError(403, "forbidden", "Administrators only.")
    query = select(AuditEntry).order_by(AuditEntry.at.desc()).limit(limit).offset(max(offset, 0))
    return [{c.name: getattr(e, c.name) for c in AuditEntry.__table__.columns}
            for e in db.scalars(query)]
