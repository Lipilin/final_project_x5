from collections.abc import Sequence
from datetime import datetime
from operator import eq, ge, lt
from uuid import UUID

from asyncpg import ExclusionViolationError
from sqlalchemy import ColumnElement, Select, func, literal, select, update
from sqlalchemy.exc import IntegrityError

from app.constants import ACTIVE_STATUSES
from app.models import Booking as BookingRow
from app.models import IdempotencyKey
from app.models import Resource as ResourceRow
from app.models import ResourceEquipment, User
from app.repositories.base import BaseRepository
from app.repositories.protocols import SavedBooking
from app.schemas.enums import BookingStatus, EquipmentType
from app.schemas.errors import ConflictError
from app.schemas.parameters import BookingListQuery
from app.schemas.requests import CreateBookingRequest
from app.schemas.responses import Booking, Resource


ACTIVE_BOOKING = BookingRow.status.in_(
    tuple(literal(status, literal_execute=True) for status in ACTIVE_STATUSES)
)
PENDING_BOOKING = BookingRow.status == literal(
    BookingStatus.PENDING.value, literal_execute=True
)


class ResourceRepository(BaseRepository):
    async def list_page(
        self,
        *,
        is_active: bool | None,
        limit: int,
        offset: int,
        equipment: Sequence[EquipmentType] = (),
    ) -> tuple[list[Resource], int]:
        page = select(ResourceRow)
        if is_active is not None:
            page = page.where(ResourceRow.is_active.is_(is_active))
        for kind in sorted(set(equipment)):
            match = select(ResourceEquipment.resource_id).where(
                ResourceEquipment.resource_id == ResourceRow.id,
                ResourceEquipment.kind == kind.value,
            )
            page = page.where(match.exists())

        count = page.with_only_columns(func.count(), maintain_column_froms=True)
        total = (await self.session.execute(count)).scalar_one()
        if offset >= total:
            return [], total
        rows = await self.session.scalars(page.order_by(ResourceRow.id).limit(limit).offset(offset))
        return [Resource.model_validate(row) for row in rows], total

    async def create(self, *, name: str, capacity: int, is_active: bool) -> Resource:
        row = ResourceRow(name=name, capacity=capacity, is_active=is_active)
        self.session.add(row)
        await self.session.flush()
        return Resource.model_validate(row)

    async def get_by_id(
        self, resource_id: int, *, for_update: bool = False
    ) -> Resource | None:
        row = await self.session.get(ResourceRow, resource_id, with_for_update=for_update)
        return Resource.model_validate(row) if row is not None else None


class BookingRepository(BaseRepository):
    async def lock_user(self, user_id: int) -> None:
        await self.session.execute(select(User.id).where(User.id == user_id).with_for_update())

    async def get_by_id(self, booking_id: int) -> Booking | None:
        row = await self.session.get(BookingRow, booking_id)
        return Booking.model_validate(row) if row is not None else None

    @staticmethod
    def _filters(query: BookingListQuery) -> list[ColumnElement[bool]]:
        filters = (
            (BookingRow.resource_id, eq, query.resource_id),
            (BookingRow.status, eq, query.status),
            (BookingRow.starts_at, ge, query.from_),
            (BookingRow.starts_at, lt, query.to),
        )
        return [compare(column, value) for column, compare, value in filters if value is not None]

    async def list_page(self, user_id: int, query: BookingListQuery) -> tuple[list[Booking], int]:
        conditions = (BookingRow.user_id == user_id, *self._filters(query))
        sort_by = {"starts_at": BookingRow.starts_at, "created_at": BookingRow.created_at}[
            query.sort.removeprefix("-")
        ]
        order = (
            (sort_by.desc(), BookingRow.id.desc())
            if query.sort.startswith("-") else (sort_by, BookingRow.id)
        )

        count = select(func.count()).select_from(BookingRow).where(*conditions)
        total = (await self.session.execute(count)).scalar_one()
        if query.offset >= total:
            return [], total
        page = select(BookingRow).where(*conditions).order_by(*order)
        rows = await self.session.scalars(page.limit(query.limit).offset(query.offset))
        return [Booking.model_validate(row) for row in rows], total

    async def list_active_intervals(
        self, resource_id: int, *, starts_at: datetime, ends_at: datetime
    ) -> list[tuple[datetime, datetime]]:
        result = await self.session.execute(self._overlapping_bookings(resource_id, starts_at, ends_at))
        return [(max(start, starts_at), min(end, ends_at)) for start, end in result]

    async def has_overlap(
        self, resource_id: int, *, starts_at: datetime, ends_at: datetime
    ) -> bool:
        overlaps = self._overlapping_bookings(resource_id, starts_at, ends_at)
        return (await self.session.execute(select(overlaps.exists()))).scalar_one()

    @staticmethod
    def _overlapping_bookings(
        resource_id: int, starts_at: datetime, ends_at: datetime
    ) -> Select[tuple[datetime, datetime]]:
        bounds = literal("[)", literal_execute=True)
        booking_range = func.tstzrange(BookingRow.starts_at, BookingRow.ends_at, bounds)
        requested_range = func.tstzrange(starts_at, ends_at, bounds)
        return select(BookingRow.starts_at, BookingRow.ends_at).where(
            BookingRow.resource_id == resource_id,
            ACTIVE_BOOKING,
            booking_range.bool_op("&&")(requested_range),
        )

    async def has_active_for_resource(self, resource_id: int, *, ends_after: datetime) -> bool:
        active = select(BookingRow.id).where(
            BookingRow.resource_id == resource_id,
            ACTIVE_BOOKING,
            BookingRow.ends_at > ends_after,
        )
        return (await self.session.execute(select(active.exists()))).scalar_one()

    async def count_active_for_user(self, user_id: int, *, ends_after: datetime) -> int:
        count = select(func.count()).select_from(BookingRow).where(
            BookingRow.user_id == user_id,
            ACTIVE_BOOKING,
            BookingRow.ends_at > ends_after,
        )
        return (await self.session.execute(count)).scalar_one()

    async def create(
        self,
        *,
        user_id: int,
        payload: CreateBookingRequest,
        created_at: datetime,
        calendar_data_stale: bool,
    ) -> Booking:
        row = BookingRow(
            user_id=user_id,
            resource_id=payload.resource_id,
            starts_at=payload.starts_at,
            ends_at=payload.ends_at,
            comment=payload.comment,
            created_at=created_at,
            calendar_data_stale=calendar_data_stale,
        )
        self.session.add(row)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            error = exc.orig.__cause__
            if (
                isinstance(error, ExclusionViolationError)
                and error.constraint_name == "bookings_no_overlap"
            ):
                raise ConflictError("SLOT_TAKEN", "Это время уже занято") from exc
            raise
        return Booking.model_validate(row)

    async def update_status(
        self, booking_id: int, *, expected_status: BookingStatus, status: BookingStatus
    ) -> Booking | None:
        statement = (
            update(BookingRow)
            .where(BookingRow.id == booking_id, BookingRow.status == expected_status.value)
            .values(status=status.value)
            .returning(BookingRow)
        )
        row = (await self.session.execute(statement)).scalar_one_or_none()
        return Booking.model_validate(row) if row is not None else None

    async def cancel_expired_pending(self, *, created_before: datetime) -> None:
        await self.session.execute(
            update(BookingRow)
            .where(PENDING_BOOKING, BookingRow.created_at <= created_before)
            .values(status=BookingStatus.CANCELLED.value)
        )

    async def get_idempotent_booking(self, user_id: int, key: UUID) -> SavedBooking | None:
        row = await self.session.get(IdempotencyKey, (user_id, key))
        if row is None:
            return None
        return SavedBooking(
            payload=CreateBookingRequest.model_validate(row.request_payload),
            booking=Booking.model_validate(row.booking_response),
        )

    async def save_idempotent_booking(self, user_id: int, key: UUID, saved: SavedBooking) -> None:
        self.session.add(
            IdempotencyKey(
                user_id=user_id,
                key=key,
                booking_id=saved.booking.id,
                request_payload=saved.payload.model_dump(mode="json"),
                booking_response=saved.booking.model_dump(mode="json"),
            )
        )
