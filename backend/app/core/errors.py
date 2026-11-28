from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException


class APIError(BaseModel):
    code: str
    message: str
    request_id: str


def error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    error = APIError(code=code, message=message, request_id=request.state.request_id)
    return JSONResponse(status_code=status_code, content=error.model_dump(), headers=headers)


async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    messages = {
        400: ("invalid_request", exc.detail),
        401: ("unauthenticated", exc.detail),
        403: ("forbidden", exc.detail),
        404: ("not_found", "The requested resource could not be found."),
        405: ("method_not_allowed", "This method is unavailable for the requested resource."),
        409: ("conflict", exc.detail),
        429: ("rate_limited", exc.detail),
    }
    code, message = messages.get(exc.status_code, ("request_failed", "The request failed."))
    return error_response(request, exc.status_code, code, message, exc.headers)


async def validation_error(request: Request, _exc: RequestValidationError) -> JSONResponse:
    return error_response(request, 422, "invalid_input", "Check the submitted values.")
