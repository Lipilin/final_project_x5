from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from app.database import SessionFactory
from app.repositories.protocols import (
    BookingRepositoryFactory,
    ResourceRepository,
    ResourceRepositoryFactory,
)
from app.schemas.errors import NotFoundError
from app.schemas.parameters import ResourceListQuery
from app.schemas.requests import CreateResourceRequest
from app.schemas.responses import (
    AvailabilityResponse,
    AvailabilitySlot,
    Pagination,
    Resource,
    ResourceList,
)


async def require_resource(
    resources: ResourceRepository, resource_id: int, *, for_update: bool = False
) -> Resource:
    resource = await resources.get_by_id(resource_id, for_update=for_update)
    if resource is None:
        raise NotFoundError("Переговорка не найдена")
    return resource


@dataclass
class ResourceService:
    session_factory: SessionFactory
    resources: ResourceRepositoryFactory
    bookings: BookingRepositoryFactory

    async def list_resources(self, query: ResourceListQuery) -> ResourceList:
        async with self.session_factory() as session:
            page, total = await self.resources(session).list_page(
                is_active=query.is_active,
                limit=query.limit,
                offset=query.offset,
                equipment=query.equipment,
            )
        return ResourceList(data=page, pagination=Pagination.from_page(query, total, len(page)))

    async def create_resource(self, payload: CreateResourceRequest) -> Resource:
        async with self.session_factory.begin() as session:
            return await self.resources(session).create(
                name=payload.name, capacity=payload.capacity, is_active=payload.is_active
            )

    async def get_resource(self, resource_id: int) -> Resource:
        async with self.session_factory() as session:
            return await require_resource(self.resources(session), resource_id)

    async def get_availability(self, resource_id: int, day: date) -> AvailabilityResponse:
        day_start = datetime.combine(day, time.min, tzinfo=UTC)
        day_end = day_start + timedelta(days=1)
        async with self.session_factory() as session:
            await require_resource(self.resources(session), resource_id)
            occupied = await self.bookings(session).list_active_intervals(
                resource_id, starts_at=day_start, ends_at=day_end
            )

        slots: list[AvailabilitySlot] = []
        free_start = day_start
        for starts_at, ends_at in sorted(occupied):
            if free_start < starts_at:
                slots.append(AvailabilitySlot(starts_at=free_start, ends_at=starts_at))
            free_start = max(free_start, ends_at)

        if free_start < day_end:
            slots.append(AvailabilitySlot(starts_at=free_start, ends_at=day_end))

        return AvailabilityResponse(resource_id=resource_id, date=day, slots=slots)
