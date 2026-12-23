from fastapi import APIRouter

from app.routers.dependencies import BEARER_HEADERS, Service
from app.schemas.errors import ApiError
from app.schemas.requests import TokenRequest
from app.schemas.responses import TokenResponse


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token")
async def issue_token(payload: TokenRequest, service: Service) -> TokenResponse:
    token = await service.issue_token(payload.username, payload.password.get_secret_value())
    if token is None:
        raise ApiError(
            401, "UNAUTHORIZED", "Неверное имя пользователя или пароль", headers=BEARER_HEADERS
        )
    return TokenResponse(access_token=token, token_type="bearer")
