from datetime import date as Date
from typing import Annotated
from uuid import UUID

from fastapi import Header, Path
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from app.schemas.enums import BookingStatus, EquipmentType


PathId = Annotated[int, Path(ge=1)]
IdempotencyKey = Annotated[UUID, Header(alias="Idempotency-Key")]


class PageQuery(BaseModel):
    limit: int = Field(default=20, ge=1)
    offset: int = Field(default=0, ge=0)

    @field_validator("limit")
    @classmethod
    def cap_limit(cls, limit: int) -> int:
        return min(limit, 100)


class ResourceListQuery(PageQuery):
    is_active: bool | None = None
    equipment: list[EquipmentType] = Field(default_factory=list)


class AvailabilityQuery(BaseModel):
    date: Date = Field(lt=Date.max)


class BookingListQuery(PageQuery):
    model_config = ConfigDict(populate_by_name=True)

    resource_id: int | None = None
    status: BookingStatus | None = None
    from_: AwareDatetime | None = Field(default=None, alias="from")
    to: AwareDatetime | None = None
    sort: str = "starts_at"
