from fastapi import APIRouter

from app.schemas.responses import HealthResponse


router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> HealthResponse:
    return HealthResponse(status="ok")
