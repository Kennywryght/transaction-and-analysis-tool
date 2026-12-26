from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status, self.code, self.message = status, code, message


async def app_error_handler(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, AppError)
    body = {"code": error.code, "detail": error.message, "request_id": request.state.request_id}
    return JSONResponse(body, status_code=error.status)
