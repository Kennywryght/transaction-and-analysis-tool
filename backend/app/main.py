from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint

from app.core.config import get_settings
from app.core.errors import AppError, app_error_handler
from app.core.logging import setup_logging
from app.modules.accounts.router import router as accounts_router
from app.modules.health.router import router as health_router
from app.modules.projects.router import router as projects_router

app = FastAPI(title="Transcription and Analysis Tool", version="0.3.0")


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


setup_logging(app)
app.add_exception_handler(AppError, app_error_handler)
app.include_router(health_router, prefix="/api/v1")
app.include_router(accounts_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
