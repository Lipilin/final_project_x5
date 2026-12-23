from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas.errors import (
    ApiError,
    BusinessValidationError,
    ConflictError,
    ErrorBody,
    ErrorDetail,
    ErrorResponse,
    ForbiddenError,
    NotFoundError,
)


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[ErrorDetail],
    *,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorBody(code=code, message=message, details=details, request_id=uuid4().hex)
    )
    return JSONResponse(status_code=status_code, content=body.model_dump(), headers=headers)


async def handle_api_error(request: Request, error: ApiError) -> JSONResponse:
    return error_response(error.status_code, error.code, str(error), [], headers=error.headers)


async def handle_validation_error(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    details = [
        ErrorDetail(
            field=".".join(map(str, item["loc"][1:])),
            issue=item["type"],
            message=item["msg"],
        )
        for item in error.errors()
    ]
    return error_response(422, "VALIDATION_ERROR", "Некорректные данные запроса", details)


async def handle_not_found(request: Request, error: NotFoundError) -> JSONResponse:
    return error_response(404, "NOT_FOUND", str(error), [])


async def handle_forbidden(request: Request, error: ForbiddenError) -> JSONResponse:
    return error_response(403, "FORBIDDEN", str(error), [])


async def handle_conflict(request: Request, error: ConflictError) -> JSONResponse:
    return error_response(409, error.code, str(error), [])


async def handle_business_validation(
    request: Request, error: BusinessValidationError
) -> JSONResponse:
    details = [ErrorDetail(field=error.field, issue="business_rule", message=str(error))]
    return error_response(422, error.code, str(error), details)
