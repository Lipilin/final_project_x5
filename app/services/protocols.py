from datetime import date
from typing import Protocol
from uuid import UUID

from app.schemas.auth import AuthenticatedUser
from app.schemas.parameters import BookingListQuery, ResourceListQuery
from app.schemas.requests import CreateBookingRequest, CreateResourceRequest
from app.schemas.responses import (
    AvailabilityResponse,
    Booking,
    BookingList,
    Resource,
    ResourceList,
)


class AuthService(Protocol):
    async def issue_token(self, username: str, password: str) -> str | None: ...

    async def authenticate(self, token: str) -> AuthenticatedUser | None: ...


class BookingServiceProtocol(Protocol):
    async def list_bookings(self, user_id: int, query: BookingListQuery) -> BookingList: ...

    async def create_booking(
        self, user_id: int, key: UUID, payload: CreateBookingRequest
    ) -> Booking: ...

    async def get_booking(self, user_id: int, booking_id: int) -> Booking: ...

    async def confirm_booking(self, user_id: int, booking_id: int) -> Booking: ...

    async def cancel_booking(self, user_id: int, booking_id: int) -> Booking: ...


class ResourceServiceProtocol(Protocol):
    async def list_resources(self, query: ResourceListQuery) -> ResourceList: ...

    async def create_resource(self, payload: CreateResourceRequest) -> Resource: ...

    async def get_resource(self, resource_id: int) -> Resource: ...

    async def get_availability(self, resource_id: int, day: date) -> AvailabilityResponse: ...
