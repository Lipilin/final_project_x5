from fastapi import APIRouter

from app.routers.dependencies import AdminUser, CurrentUser, Equipment
from app.schemas.parameters import PathId
from app.schemas.requests import SetEquipmentRequest
from app.schemas.responses import EquipmentResponse


router = APIRouter(prefix="/resources", tags=["equipment"])


@router.get("/{resource_id}/equipment")
async def get_equipment(
    resource_id: PathId, user: CurrentUser, service: Equipment
) -> EquipmentResponse:
    return await service.get_equipment(resource_id)


@router.put("/{resource_id}/equipment")
async def set_equipment(
    resource_id: PathId, payload: SetEquipmentRequest, admin: AdminUser, service: Equipment
) -> EquipmentResponse:
    return await service.set_equipment(resource_id, payload)
