from sqlalchemy import delete, select

from app.models import ResourceEquipment
from app.repositories.base import BaseRepository
from app.schemas.enums import EquipmentType


class EquipmentRepository(BaseRepository):
    async def get_for_resource(self, resource_id: int) -> set[EquipmentType]:
        query = select(ResourceEquipment.kind).where(ResourceEquipment.resource_id == resource_id)
        return {EquipmentType(kind) for kind in await self.session.scalars(query)}

    async def update(
        self, resource_id: int, *, add: set[EquipmentType], remove: set[EquipmentType]
    ) -> None:
        if remove:
            await self.session.execute(
                delete(ResourceEquipment).where(
                    ResourceEquipment.resource_id == resource_id,
                    ResourceEquipment.kind.in_(remove),
                )
            )
        self.session.add_all(
            ResourceEquipment(resource_id=resource_id, kind=kind.value) for kind in add
        )
