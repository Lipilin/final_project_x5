from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.repositories.protocols import BookingRepository, ResourceRepository
from app.schemas.auth import AuthenticatedUser
from app.schemas.errors import ApiError
from app.services.bookings import BookingService
from app.services.protocols import AuthService, BookingServiceProtocol, ResourceServiceProtocol
from app.services.resources import ResourceService


BEARER_HEADERS = {"WWW-Authenticate": "Bearer"}
bearer_auth = HTTPBearer(scheme_name="bearerAuth", auto_error=False)


def get_service() -> AuthService:
    raise ApiError(503, "SERVICE_UNAVAILABLE", "Сервис бронирования не подключён")


Service = Annotated[AuthService, Depends(get_service)]


def require_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_auth)],
) -> str:
    if credentials is None:
        raise ApiError(401, "UNAUTHORIZED", "Требуется токен доступа", headers=BEARER_HEADERS)
    return credentials.credentials


async def get_current_user(
    token: Annotated[str, Depends(require_token)], service: Service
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
        raise ApiError(403, "FORBIDDEN", "Создавать переговорки может только администратор")
    return user


AdminUser = Annotated[AuthenticatedUser, Depends(require_admin)]


def get_resource_repository() -> ResourceRepository:
    raise ApiError(503, "SERVICE_UNAVAILABLE", "Хранилище переговорок не подключено")


def get_booking_repository() -> BookingRepository:
    raise ApiError(503, "SERVICE_UNAVAILABLE", "Хранилище броней не подключено")


def get_resource_service(
    resources: Annotated[ResourceRepository, Depends(get_resource_repository)],
    bookings: Annotated[BookingRepository, Depends(get_booking_repository)],
) -> ResourceServiceProtocol:
    return ResourceService(resources, bookings)


def get_booking_service(
    bookings: Annotated[BookingRepository, Depends(get_booking_repository)],
    resources: Annotated[ResourceRepository, Depends(get_resource_repository)],
) -> BookingServiceProtocol:
    return BookingService(bookings, resources)


Resources = Annotated[ResourceServiceProtocol, Depends(get_resource_service)]
Bookings = Annotated[BookingServiceProtocol, Depends(get_booking_service)]
