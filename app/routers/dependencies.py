from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.calendar import get_calendar
from app.database import SessionFactory
from app.repositories.auth import AuthRepository
from app.repositories.equipment import EquipmentRepository
from app.repositories.sqlalchemy import BookingRepository, ResourceRepository
from app.schemas.auth import AuthenticatedUser
from app.schemas.errors import ApiError
from app.services.auth import AuthService
from app.services.bookings import BookingService
from app.services.equipment import EquipmentService
from app.services.protocols import (
    AuthServiceProtocol,
    BookingServiceProtocol,
    EquipmentServiceProtocol,
    ProductionCalendar,
    ResourceServiceProtocol,
)
from app.services.resources import ResourceService


BEARER_HEADERS = {"WWW-Authenticate": "Bearer"}
bearer_auth = HTTPBearer(scheme_name="bearerAuth", auto_error=False)


def get_app_session_factory(request: Request) -> SessionFactory:
    return request.state.session_factory


SessionFactoryDep = Annotated[SessionFactory, Depends(get_app_session_factory)]


def get_auth_service(session_factory: SessionFactoryDep) -> AuthServiceProtocol:
    return AuthService(session_factory, auth=AuthRepository)


Auth = Annotated[AuthServiceProtocol, Depends(get_auth_service)]


def require_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_auth)],
) -> str:
    if credentials is None:
        raise ApiError(401, "UNAUTHORIZED", "Требуется токен доступа", headers=BEARER_HEADERS)
    return credentials.credentials


async def get_current_user(
    token: Annotated[str, Depends(require_token)], service: Auth
) -> AuthenticatedUser:
    user = await service.authenticate(token)
    if user is None:
        raise ApiError(
            401, "UNAUTHORIZED", "Недействительный токен доступа", headers=BEARER_HEADERS
        )
    return user


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> AuthenticatedUser:
    if user.role != "admin":
        raise ApiError(403, "FORBIDDEN", "Для операции требуются права администратора")
    return user


AdminUser = Annotated[AuthenticatedUser, Depends(require_admin)]


def get_booking_service(
    session_factory: SessionFactoryDep,
    calendar: Annotated[ProductionCalendar, Depends(get_calendar, scope="lifespan")],
) -> BookingServiceProtocol:
    return BookingService(
        session_factory,
        bookings=BookingRepository,
        resources=ResourceRepository,
        calendar=calendar,
    )


def get_resource_service(session_factory: SessionFactoryDep) -> ResourceServiceProtocol:
    return ResourceService(session_factory, resources=ResourceRepository, bookings=BookingRepository)


def get_equipment_service(session_factory: SessionFactoryDep) -> EquipmentServiceProtocol:
    return EquipmentService(
        session_factory,
        resources=ResourceRepository,
        bookings=BookingRepository,
        equipment=EquipmentRepository,
    )


Equipment = Annotated[EquipmentServiceProtocol, Depends(get_equipment_service)]
Resources = Annotated[ResourceServiceProtocol, Depends(get_resource_service)]
Bookings = Annotated[BookingServiceProtocol, Depends(get_booking_service)]
