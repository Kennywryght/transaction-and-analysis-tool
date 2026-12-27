"""Audit log (FR-110): records sensitive requests in one place."""

import logging
import re
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from starlette.middleware.base import RequestResponseEndpoint

from app.core.db import get_session
from app.modules.audit.models import AuditEntry

RULES = [(method, re.compile(f"^/api/v1{pattern}$"), action) for method, pattern, action in (
    ("POST", "/auth/login", "sign_in"),
    ("POST", "/auth/password-reset/confirm", "password_reset"),
    ("POST", "/auth/sessions/revoke-others", "sessions_revoked"),
    ("POST|PATCH|DELETE", "/projects/[^/]+/(members|invitations)(/[^/]+)?", "permission_change"),
    ("PATCH", "/admin/users/[^/]+", "permission_change"),
    ("POST", "/account/delete", "deletion"),
    ("GET", ".*/export\\.(txt|docx|pdf|zip)", "export"),
    ("DELETE", ".*", "deletion"),
    ("POST", "/recordings/[^/]+/transcriptions", "provider_submission"),
)]


def action_for(method: str, path: str) -> str | None:
    return next((a for m, p, a in RULES if method in m.split("|") and p.match(path)), None)


def save(app: FastAPI, entry: AuditEntry) -> None:
    sessions = app.dependency_overrides.get(get_session, get_session)()
    db = next(sessions)
    try:
        db.add(entry)
        db.commit()
    finally:
        sessions.close()


def setup_audit(app: FastAPI) -> None:
    @app.middleware("http")
    async def audit(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        action = action_for(request.method, request.url.path)
        # Failed sign-ins are recorded too; other failures changed nothing.
        if action and (response.status_code < 400 or action == "sign_in"):
            entry = AuditEntry(
                at=datetime.now(UTC), action=action, path=request.url.path[:300],
                user_id=getattr(request.state, "user_id", None), status=response.status_code,
                ip=request.client.host if request.client else "")
            try:
                await run_in_threadpool(save, app, entry)
            except Exception:
                logging.getLogger("app").exception("Audit entry could not be saved")
        return response
