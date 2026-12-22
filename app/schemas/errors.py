from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    field: str
    issue: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail]
    request_id: str = Field(min_length=1)


class ErrorResponse(BaseModel):
    error: ErrorBody
