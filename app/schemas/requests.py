from pydantic import AwareDatetime, BaseModel, Field, SecretStr

from app.schemas.enums import EquipmentType


class TokenRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=128)


class CreateResourceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(ge=1, le=500, strict=True)
    is_active: bool = Field(default=True, strict=True)


class CreateBookingRequest(BaseModel):
    resource_id: int = Field(ge=1, strict=True)
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    comment: str | None = Field(default=None, max_length=500)


class SetEquipmentRequest(BaseModel):
    equipment: set[EquipmentType]
