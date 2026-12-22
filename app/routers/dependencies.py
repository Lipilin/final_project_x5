from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.routers.errors import ApiError
from app.schemas.auth import AuthenticatedUser
from app.services.protocols import BookingService


BEARER_HEADERS = {"WWW-Authenticate": "Bearer"}
bearer_auth = HTTPBearer(scheme_name="bearerAuth", auto_error=False)


def get_service() -> BookingService:
    raise ApiError(503, "SERVICE_UNAVAILABLE", "Сервис бронирования не подключён")


Service = Annotated[BookingService, Depends(get_service)]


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
