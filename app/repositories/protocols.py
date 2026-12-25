from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.auth import AuthenticatedUser
from app.schemas.enums import BookingStatus, EquipmentType
from app.schemas.parameters import BookingListQuery
from app.schemas.requests import CreateBookingRequest
from app.schemas.responses import Booking, Resource


class AuthRepository(Protocol):
    async def get_credentials(self, username: str) -> tuple[int, str] | None: ...

    async def save_token(self, user_id: int, token_hash: str, expires_at: datetime) -> None: ...

    async def get_user_by_token(self, token_hash: str) -> AuthenticatedUser | None: ...


class EquipmentRepository(Protocol):
    async def get_for_resource(self, resource_id: int) -> set[EquipmentType]: ...

    async def update(
        self, resource_id: int, *, add: set[EquipmentType], remove: set[EquipmentType]
    ) -> None: ...


class ResourceRepository(Protocol):
    async def list_page(
        self,
        *,
        is_active: bool | None,
        limit: int,
        offset: int,
        equipment: Sequence[EquipmentType] = (),
    ) -> tuple[list[Resource], int]: ...

    async def create(self, *, name: str, capacity: int, is_active: bool) -> Resource: ...

    async def get_by_id(
        self, resource_id: int, *, for_update: bool = False
    ) -> Resource | None: ...


@dataclass(frozen=True, slots=True)
class SavedBooking:
    payload: CreateBookingRequest
    booking: Booking


class BookingRepository(Protocol):
    async def lock_user(self, user_id: int) -> None: ...

    async def get_by_id(self, booking_id: int) -> Booking | None: ...

    async def list_page(
        self, user_id: int, query: BookingListQuery
    ) -> tuple[list[Booking], int]: ...

    async def list_active_intervals(
        self, resource_id: int, *, starts_at: datetime, ends_at: datetime
    ) -> Sequence[tuple[datetime, datetime]]: ...

    async def has_overlap(
        self, resource_id: int, *, starts_at: datetime, ends_at: datetime
    ) -> bool: ...

    async def has_active_for_resource(self, resource_id: int, *, ends_after: datetime) -> bool: ...

    async def count_active_for_user(self, user_id: int, *, ends_after: datetime) -> int: ...

    async def create(
        self,
        *,
        user_id: int,
        payload: CreateBookingRequest,
        created_at: datetime,
        calendar_data_stale: bool,
    ) -> Booking: ...

    async def update_status(
        self, booking_id: int, *, expected_status: BookingStatus, status: BookingStatus
    ) -> Booking | None: ...

    async def cancel_expired_pending(self, *, created_before: datetime) -> None: ...

    async def get_idempotent_booking(self, user_id: int, key: UUID) -> SavedBooking | None: ...

    async def save_idempotent_booking(
        self, user_id: int, key: UUID, saved: SavedBooking
    ) -> None: ...


AuthRepositoryFactory = Callable[[AsyncSession], AuthRepository]
BookingRepositoryFactory = Callable[[AsyncSession], BookingRepository]
EquipmentRepositoryFactory = Callable[[AsyncSession], EquipmentRepository]
ResourceRepositoryFactory = Callable[[AsyncSession], ResourceRepository]
