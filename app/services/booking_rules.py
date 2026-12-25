from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.calendar import CalendarDay
from app.constants import CONFIRMATION_TIMEOUT, MAX_ACTIVE_BOOKINGS
from app.repositories.protocols import BookingRepository, ResourceRepository, SavedBooking
from app.schemas.enums import BookingStatus
from app.schemas.errors import BusinessValidationError, ConflictError, ForbiddenError, NotFoundError
from app.schemas.requests import CreateBookingRequest
from app.schemas.responses import Booking
from app.services.resources import require_resource


@dataclass(frozen=True, slots=True)
class BookingRuleContext:
    user_id: int
    payload: CreateBookingRequest
    now: datetime
    calendar_day: CalendarDay


class BookingRule(ABC):
    @abstractmethod
    async def validate(self, context: BookingRuleContext) -> None: ...


class FutureStartRule(BookingRule):
    async def validate(self, context: BookingRuleContext) -> None:
        if context.payload.starts_at <= context.now:
            raise BusinessValidationError("starts_at", "Начало брони должно быть в будущем")


class BookingScheduleRule(BookingRule):
    async def validate(self, context: BookingRuleContext) -> None:
        starts_at, ends_at = context.payload.starts_at, context.payload.ends_at
        if not timedelta(minutes=15) <= ends_at - starts_at <= timedelta(hours=8):
            raise BusinessValidationError(
                "ends_at", "Длительность брони должна быть от 15 минут до 8 часов"
            )
        if starts_at.minute % 15 or starts_at.second or starts_at.microsecond:
            raise BusinessValidationError("starts_at", "Начало брони должно быть кратно 15 минутам")


class WorkingDayRule(BookingRule):
    async def validate(self, context: BookingRuleContext) -> None:
        if not context.calendar_day.is_working_day:
            raise BusinessValidationError(
                "starts_at", "Бронировать можно только в рабочий день", code="NON_WORKING_DAY"
            )


class ActiveResourceRule(BookingRule):
    def __init__(self, resources: ResourceRepository) -> None:
        self.resources = resources

    async def validate(self, context: BookingRuleContext) -> None:
        resource = await require_resource(self.resources, context.payload.resource_id, for_update=True)
        if not resource.is_active:
            raise ConflictError("RESOURCE_INACTIVE", "Переговорка неактивна")


class FreeSlotRule(BookingRule):
    def __init__(self, bookings: BookingRepository) -> None:
        self.bookings = bookings

    async def validate(self, context: BookingRuleContext) -> None:
        payload = context.payload
        if await self.bookings.has_overlap(
            payload.resource_id, starts_at=payload.starts_at, ends_at=payload.ends_at
        ):
            raise ConflictError("SLOT_TAKEN", "Это время уже занято")


class BookingQuotaRule(BookingRule):
    def __init__(self, bookings: BookingRepository) -> None:
        self.bookings = bookings

    async def validate(self, context: BookingRuleContext) -> None:
        count = await self.bookings.count_active_for_user(
            context.user_id, ends_after=context.now
        )
        if count >= MAX_ACTIVE_BOOKINGS:
            raise ConflictError("BOOKING_LIMIT_REACHED", "Достигнут лимит активных броней")


class BookingCreationRules(BookingRule):
    def __init__(
        self,
        bookings: BookingRepository,
        resources: ResourceRepository,
        extra_rules: Sequence[BookingRule] = (),
    ) -> None:
        self.rules = (
            FutureStartRule(),
            BookingScheduleRule(),
            WorkingDayRule(),
            ActiveResourceRule(resources),
            FreeSlotRule(bookings),
            BookingQuotaRule(bookings),
            *extra_rules,
        )

    async def validate(self, context: BookingRuleContext) -> None:
        for rule in self.rules:
            await rule.validate(context)


def replay_booking(saved: SavedBooking, payload: CreateBookingRequest) -> Booking:
    if saved.payload != payload:
        raise ConflictError("IDEMPOTENCY_MISMATCH", "Ключ использован с другим телом запроса")
    return saved.booking


def require_owned_booking(booking: Booking | None, user_id: int) -> Booking:
    if booking is None:
        raise NotFoundError("Бронь не найдена")
    if booking.user_id != user_id:
        raise ForbiddenError("Операция доступна только владельцу брони")
    return booking


def validate_status_change(booking: Booking, target: BookingStatus, now: datetime) -> None:
    allowed = {
        BookingStatus.CONFIRMED: (BookingStatus.PENDING,),
        BookingStatus.CANCELLED: (BookingStatus.PENDING, BookingStatus.CONFIRMED),
    }
    if booking.status not in allowed.get(target, ()):
        raise ConflictError("INVALID_STATE", "Операция недоступна для текущего статуса")
    if target == BookingStatus.CONFIRMED and now >= booking.created_at + CONFIRMATION_TIMEOUT:
        raise ConflictError("INVALID_STATE", "Срок подтверждения брони истёк")
