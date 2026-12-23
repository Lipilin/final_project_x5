from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.repositories.protocols import BookingRepository, ResourceRepository, SavedBooking
from app.schemas.enums import BookingStatus
from app.schemas.errors import ConflictError, ForbiddenError, NotFoundError
from app.schemas.parameters import BookingListQuery
from app.schemas.requests import CreateBookingRequest
from app.schemas.responses import Booking, BookingList, Pagination
from app.services.booking_rules import (
    ActiveResourceRule,
    BookingQuotaRule,
    BookingRule,
    BookingRuleContext,
    BookingScheduleRule,
    FreeSlotRule,
    FutureStartRule,
)


class BookingService:
    def __init__(
        self,
        bookings: BookingRepository,
        resources: ResourceRepository,
        *,
        rules: Sequence[BookingRule] = (),
    ) -> None:
        self.bookings = bookings
        self.rules = (
            FutureStartRule(),
            BookingScheduleRule(),
            ActiveResourceRule(resources),
            FreeSlotRule(bookings),
            BookingQuotaRule(bookings),
            *rules,
        )

    async def list_bookings(self, user_id: int, query: BookingListQuery) -> BookingList:
        limit = min(query.limit, 100)
        bookings, total = await self.bookings.list_page(
            user_id, query.model_copy(update={"limit": limit})
        )
        return BookingList(
            data=bookings,
            pagination=Pagination(
                total=total,
                limit=limit,
                offset=query.offset,
                has_more=query.offset + len(bookings) < total,
            ),
        )

    async def create_booking(
        self, user_id: int, key: UUID, payload: CreateBookingRequest
    ) -> Booking:
        payload = payload.model_copy(
            update={
                "starts_at": payload.starts_at.astimezone(UTC),
                "ends_at": payload.ends_at.astimezone(UTC),
            }
        )

        async with self.bookings.transaction():
            await self.bookings.lock_user(user_id)
            existing = await self._replay(user_id, key, payload)
            if existing is not None:
                return existing

            context = BookingRuleContext(user_id, payload, datetime.now(UTC))
            for rule in self.rules:
                await rule.validate(context)

            booking = await self.bookings.create(
                user_id=user_id,
                payload=payload,
                created_at=context.now,
                calendar_data_stale=False,
            )
            await self.bookings.save_idempotent_booking(
                user_id, key, SavedBooking(payload, booking.model_copy(deep=True))
            )
            return booking

    async def _replay(
        self, user_id: int, key: UUID, payload: CreateBookingRequest
    ) -> Booking | None:
        saved = await self.bookings.get_idempotent_booking(user_id, key)
        if saved is None:
            return None
        if saved.payload != payload:
            raise ConflictError("IDEMPOTENCY_MISMATCH", "Ключ использован с другим телом запроса")
        return saved.booking

    async def get_booking(self, user_id: int, booking_id: int) -> Booking:
        booking = await self.bookings.get_by_id(booking_id)
        if booking is None:
            raise NotFoundError("Бронь не найдена")
        if booking.user_id != user_id:
            raise ForbiddenError("Операция доступна только владельцу брони")
        return booking

    async def confirm_booking(self, user_id: int, booking_id: int) -> Booking:
        return await self._change_status(
            user_id, booking_id, BookingStatus.CONFIRMED, (BookingStatus.PENDING,)
        )

    async def cancel_booking(self, user_id: int, booking_id: int) -> Booking:
        return await self._change_status(
            user_id, booking_id, BookingStatus.CANCELLED,
            (BookingStatus.PENDING, BookingStatus.CONFIRMED),
        )

    async def _change_status(
        self,
        user_id: int,
        booking_id: int,
        target: BookingStatus,
        allowed: tuple[BookingStatus, ...],
    ) -> Booking:
        async with self.bookings.transaction():
            booking = await self.get_booking(user_id, booking_id)
            if booking.status not in allowed:
                raise ConflictError("INVALID_STATE", "Операция недоступна для текущего статуса")
            if target == BookingStatus.CONFIRMED and datetime.now(UTC) >= booking.created_at + timedelta(minutes=15):
                raise ConflictError("INVALID_STATE", "Срок подтверждения брони истёк")
            updated = await self.bookings.update_status(
                booking.id, expected_status=booking.status, status=target
            )
            if updated is None:
                raise ConflictError("INVALID_STATE", "Статус брони уже изменился")
            return updated
