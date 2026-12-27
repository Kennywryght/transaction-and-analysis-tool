import uuid
from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, UTCDateTime


class AuditEntry(Base):
    """Append-only. No foreign keys, so entries outlive what they describe."""

    __tablename__ = "audit_log"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    user_id: Mapped[uuid.UUID | None]
    action: Mapped[str] = mapped_column(String(30))
    path: Mapped[str] = mapped_column(String(300))
    status: Mapped[int]
    ip: Mapped[str] = mapped_column(String(45))
