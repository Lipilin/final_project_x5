from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from app.database import SessionFactory
from app.repositories.protocols import (
    BookingRepositoryFactory,
    ResourceRepositoryFactory,
    SavedBooking,
)
from app.schemas.enums import BookingStatus
from app.schemas.errors import ConflictError
from app.schemas.parameters import BookingListQuery
from app.schemas.requests import CreateBookingRequest
from app.schemas.responses import Booking, BookingList, Pagination
from app.services.booking_rules import (
    BookingCreationRules,
    BookingRule,
    BookingRuleContext,
    replay_booking,
    require_owned_booking,
    validate_status_change,
)
from app.services.protocols import ProductionCalendar


class BookingService:
    def __init__(
        self,
        session_factory: SessionFactory,
        *,
        bookings: BookingRepositoryFactory,
        resources: ResourceRepositoryFactory,
        calendar: ProductionCalendar,
        rules: Sequence[BookingRule] = (),
    ) -> None:
        self.session_factory = session_factory
        self.bookings = bookings
        self.resources = resources
        self.calendar = calendar
        self.extra_rules = tuple(rules)

    async def list_bookings(self, user_id: int, query: BookingListQuery) -> BookingList:
        async with self.session_factory() as session:
            page, total = await self.bookings(session).list_page(user_id, query)
        return BookingList(data=page, pagination=Pagination.from_page(query, total, len(page)))

    async def create_booking(
        self, user_id: int, key: UUID, payload: CreateBookingRequest
    ) -> Booking:
        payload = payload.model_copy(
            update={
                "starts_at": payload.starts_at.astimezone(UTC),
                "ends_at": payload.ends_at.astimezone(UTC),
            }
        )
        calendar_day = await self.calendar.get_day(payload.starts_at.date())
        async with self.session_factory.begin() as session:
            bookings = self.bookings(session)
            await bookings.lock_user(user_id)
            saved = await bookings.get_idempotent_booking(user_id, key)
            if saved is not None:
                return replay_booking(saved, payload)

            context = BookingRuleContext(user_id, payload, datetime.now(UTC), calendar_day)
            rules = BookingCreationRules(bookings, self.resources(session), self.extra_rules)
            await rules.validate(context)

            booking = await bookings.create(
                user_id=user_id,
                payload=payload,
                created_at=context.now,
                calendar_data_stale=calendar_day.stale,
            )
            await bookings.save_idempotent_booking(user_id, key, SavedBooking(payload, booking))
            return booking

    async def get_booking(self, user_id: int, booking_id: int) -> Booking:
        async with self.session_factory() as session:
            booking = await self.bookings(session).get_by_id(booking_id)
            return require_owned_booking(booking, user_id)

    async def confirm_booking(self, user_id: int, booking_id: int) -> Booking:
        return await self._change_status(user_id, booking_id, BookingStatus.CONFIRMED)

    async def cancel_booking(self, user_id: int, booking_id: int) -> Booking:
        return await self._change_status(user_id, booking_id, BookingStatus.CANCELLED)

    async def _change_status(
        self, user_id: int, booking_id: int, target: BookingStatus
    ) -> Booking:
        async with self.session_factory.begin() as session:
            bookings = self.bookings(session)
            booking = require_owned_booking(await bookings.get_by_id(booking_id), user_id)
            validate_status_change(booking, target, datetime.now(UTC))
            updated = await bookings.update_status(
                booking.id, expected_status=booking.status, status=target
            )
            if updated is None:
                raise ConflictError("INVALID_STATE", "Статус брони уже изменился")
            return updated
