from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint

from app.core.config import get_settings
from app.core.errors import AppError, app_error_handler
from app.core.logging import setup_logging
from app.modules.accounts.router import router as accounts_router
from app.modules.admin.router import router as account_router
from app.modules.analysis.cases import router as cases_router
from app.modules.analysis.router import router as analysis_router
from app.modules.analysis.themes_router import router as themes_router
from app.modules.audit.router import router as audit_router
from app.modules.audit.service import setup_audit
from app.modules.exports.router import router as exports_router
from app.modules.health.router import router as health_router
from app.modules.media.router import router as media_router
from app.modules.projects.router import router as projects_router
from app.modules.reports.router import router as reports_router
from app.modules.transcription.editing_router import router as editing_router
from app.modules.transcription.redaction_router import router as redaction_router
from app.modules.transcription.router import router as transcription_router

app = FastAPI(title="Transcription and Analysis Tool", version="0.10.0")


@app.middleware("http")
async def check_origin(request: Request, call_next: RequestResponseEndpoint) -> Response:
    """Cross-site request forgery protection, together with SameSite=Strict cookies."""
    origin = request.headers.get("origin")
    if origin and request.method not in ("GET", "HEAD", "OPTIONS"):
        settings = get_settings()
        allowed = {settings.app_url, settings.api_url, "http://127.0.0.1:8000"}
        if origin not in allowed:
            return JSONResponse({"code": "bad_origin", "detail": "Request blocked."}, 403)
    return await call_next(request)


setup_audit(app)
setup_logging(app)
app.add_exception_handler(AppError, app_error_handler)
app.include_router(health_router, prefix="/api/v1")
app.include_router(accounts_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(media_router, prefix="/api/v1")
app.include_router(transcription_router, prefix="/api/v1")
app.include_router(editing_router, prefix="/api/v1")
app.include_router(redaction_router, prefix="/api/v1")
app.include_router(analysis_router, prefix="/api/v1")
app.include_router(themes_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")
app.include_router(exports_router, prefix="/api/v1")
app.include_router(cases_router, prefix="/api/v1")
app.include_router(account_router, prefix="/api/v1")
