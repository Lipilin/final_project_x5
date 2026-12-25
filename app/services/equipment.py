from dataclasses import dataclass
from datetime import UTC, datetime

from app.database import SessionFactory
from app.repositories.protocols import (
    BookingRepositoryFactory,
    EquipmentRepositoryFactory,
    ResourceRepositoryFactory,
)
from app.schemas.errors import ConflictError
from app.schemas.requests import SetEquipmentRequest
from app.schemas.responses import EquipmentResponse
from app.services.resources import require_resource


@dataclass
class EquipmentService:
    session_factory: SessionFactory
    resources: ResourceRepositoryFactory
    bookings: BookingRepositoryFactory
    equipment: EquipmentRepositoryFactory

    async def get_equipment(self, resource_id: int) -> EquipmentResponse:
        async with self.session_factory() as session:
            await require_resource(self.resources(session), resource_id)
            items = await self.equipment(session).get_for_resource(resource_id)
            return EquipmentResponse(resource_id=resource_id, equipment=sorted(items))

    async def set_equipment(
        self, resource_id: int, payload: SetEquipmentRequest
    ) -> EquipmentResponse:
        async with self.session_factory.begin() as session:
            await require_resource(self.resources(session), resource_id, for_update=True)
            equipment = self.equipment(session)
            current = await equipment.get_for_resource(resource_id)
            remove = current - payload.equipment
            if remove and await self.bookings(session).has_active_for_resource(
                resource_id, ends_after=datetime.now(UTC)
            ):
                raise ConflictError(
                    "EQUIPMENT_IN_USE",
                    "Нельзя убрать оборудование, пока у переговорки есть активные брони",
                )
            await equipment.update(resource_id, add=payload.equipment - current, remove=remove)
            return EquipmentResponse(resource_id=resource_id, equipment=sorted(payload.equipment))
