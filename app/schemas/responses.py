from datetime import date as Date
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.schemas.enums import BookingStatus


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"]


class Resource(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int
    is_active: bool
    created_at: AwareDatetime


class Booking(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resource_id: int
    user_id: int
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    status: BookingStatus
    comment: str | None
    created_at: AwareDatetime
    calendar_data_stale: bool = False


class Pagination(BaseModel):
    total: int = Field(ge=0)
    limit: int
    offset: int
    has_more: bool


class ResourceList(BaseModel):
    data: list[Resource]
    pagination: Pagination


class BookingList(BaseModel):
    data: list[Booking]
    pagination: Pagination


class AvailabilitySlot(BaseModel):
    starts_at: AwareDatetime
    ends_at: AwareDatetime


class AvailabilityResponse(BaseModel):
    resource_id: int
    date: Date
    slots: list[AvailabilitySlot]


class HealthResponse(BaseModel):
    status: Literal["ok"]
