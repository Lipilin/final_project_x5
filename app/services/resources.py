from datetime import UTC, date, datetime, time, timedelta

from app.repositories.protocols import BookingRepository, ResourceRepository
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


class ResourceService:
    def __init__(self, resources: ResourceRepository, bookings: BookingRepository) -> None:
        self.resources = resources
        self.bookings = bookings

    async def list_resources(self, query: ResourceListQuery) -> ResourceList:
        limit = query.limit
        resources, total = await self.resources.list_page(
            is_active=query.is_active, limit=limit, offset=query.offset
        )
        return ResourceList(
            data=resources,
            pagination=Pagination(
                total=total,
                limit=limit,
                offset=query.offset,
                has_more=query.offset + len(resources) < total,
            ),
        )

    async def create_resource(self, payload: CreateResourceRequest) -> Resource:
        return await self.resources.create(
            name=payload.name, capacity=payload.capacity, is_active=payload.is_active
        )

    async def get_resource(self, resource_id: int) -> Resource:
        resource = await self.resources.get_by_id(resource_id)
        if resource is None:
            raise NotFoundError("Переговорка не найдена")
        return resource

    async def get_availability(self, resource_id: int, day: date) -> AvailabilityResponse:
        await self.get_resource(resource_id)

        day_start = datetime.combine(day, time.min, tzinfo=UTC)
        day_end = day_start + timedelta(days=1)
        occupied = await self.bookings.list_active_intervals(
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
