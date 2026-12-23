from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.repositories.protocols import BookingRepository, ResourceRepository
from app.schemas.errors import BusinessValidationError, ConflictError, NotFoundError
from app.schemas.requests import CreateBookingRequest


@dataclass(frozen=True, slots=True)
class BookingRuleContext:
    user_id: int
    payload: CreateBookingRequest
    now: datetime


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


class ActiveResourceRule(BookingRule):
    def __init__(self, resources: ResourceRepository) -> None:
        self.resources = resources

    async def validate(self, context: BookingRuleContext) -> None:
        resource = await self.resources.get_by_id(context.payload.resource_id)
        if resource is None:
            raise NotFoundError("Переговорка не найдена")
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
        if count >= 5:
            raise ConflictError("BOOKING_LIMIT_REACHED", "Достигнут лимит активных броней")
