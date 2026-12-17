"""Centralized exception handling with a consistent JSON error contract.

Every error response uses the envelope::

    {"error": {"code": "...", "message": "...", "details": [...]}}

Stack traces and internal implementation details are never returned to
clients. Unexpected exceptions are logged server side without request
payloads or other sensitive data.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger
from app.schemas.errors import ErrorBody, ErrorDetail, ErrorResponse

logger = get_logger(__name__)

_ERROR_CODE_BY_STATUS: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    415: "UNSUPPORTED_MEDIA_TYPE",
    422: "UNPROCESSABLE_ENTITY",
    429: "TOO_MANY_REQUESTS",
    500: "INTERNAL_SERVER_ERROR",
    502: "BAD_GATEWAY",
    503: "SERVICE_UNAVAILABLE",
}


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[ErrorDetail] | None = None,
) -> JSONResponse:
    payload = ErrorResponse(error=ErrorBody(code=code, message=message, details=details or []))
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = _ERROR_CODE_BY_STATUS.get(exc.status_code, f"HTTP_{exc.status_code}")
    message = exc.detail if isinstance(exc.detail, str) and exc.detail else "Request failed"
    if exc.status_code >= 500:
        logger.warning("HTTP %s on %s %s", exc.status_code, request.method, request.url.path)
    return _error_response(exc.status_code, code, message)


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    details = [
        ErrorDetail(
            loc=[str(part) for part in error.get("loc", [])],
            msg=str(error.get("msg", "Invalid value")),
            type=str(error.get("type", "value_error")),
        )
        for error in exc.errors()
    ]
    logger.debug(
        "Request validation failed on %s %s (%d error(s))",
        request.method,
        request.url.path,
        len(details),
    )
    return _error_response(422, "VALIDATION_ERROR", "Request validation failed", details)


async def unexpected_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unhandled exception on %s %s", request.method, request.url.path, exc_info=exc
    )
    return _error_response(
        500, "INTERNAL_SERVER_ERROR", "An unexpected internal error occurred."
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach the centralized exception handlers to an application instance."""
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unexpected_exception_handler)
