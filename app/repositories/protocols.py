from collections.abc import Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.schemas.enums import BookingStatus
from app.schemas.parameters import BookingListQuery
from app.schemas.requests import CreateBookingRequest
from app.schemas.responses import Booking, Resource


class ResourceRepository(Protocol):
    async def list_page(
        self, *, is_active: bool | None, limit: int, offset: int
    ) -> tuple[list[Resource], int]: ...

    async def create(self, *, name: str, capacity: int, is_active: bool) -> Resource: ...

    async def get_by_id(self, resource_id: int) -> Resource | None: ...


@dataclass(frozen=True, slots=True)
class SavedBooking:
    payload: CreateBookingRequest
    booking: Booking


class BookingRepository(Protocol):
    def transaction(self) -> AbstractAsyncContextManager[None]: ...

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

    async def get_idempotent_booking(self, user_id: int, key: UUID) -> SavedBooking | None: ...

    async def save_idempotent_booking(
        self, user_id: int, key: UUID, saved: SavedBooking
    ) -> None: ...
