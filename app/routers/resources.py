from typing import Annotated

from fastapi import APIRouter, Query, Request, Response

from app.routers.dependencies import AdminUser, CurrentUser, Resources
from app.schemas.parameters import AvailabilityQuery, PathId, ResourceListQuery
from app.schemas.requests import CreateResourceRequest
from app.schemas.responses import AvailabilityResponse, Resource, ResourceList


router = APIRouter(prefix="/resources", tags=["resources"])


@router.get("")
async def list_resources(
    query: Annotated[ResourceListQuery, Query()], user: CurrentUser, service: Resources
) -> ResourceList:
    return await service.list_resources(query)


@router.post("", status_code=201)
async def create_resource(
    payload: CreateResourceRequest,
    request: Request,
    response: Response,
    admin: AdminUser,
    service: Resources,
) -> Resource:
    resource = await service.create_resource(payload)
    response.headers["Location"] = request.url_for("get_resource", resource_id=resource.id).path
    return resource


@router.get("/{resource_id}")
async def get_resource(resource_id: PathId, user: CurrentUser, service: Resources) -> Resource:
    return await service.get_resource(resource_id)


@router.get("/{resource_id}/availability")
async def get_availability(
    resource_id: PathId,
    query: Annotated[AvailabilityQuery, Query()],
    user: CurrentUser,
    service: Resources,
) -> AvailabilityResponse:
    return await service.get_availability(resource_id, query.date)
