from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas.errors import ErrorBody, ErrorDetail, ErrorResponse


class ApiError(Exception):
    def __init__(
        self, status_code: int, code: str, message: str, *, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.headers = headers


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
