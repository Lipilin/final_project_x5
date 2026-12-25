from asyncio import CancelledError, create_task
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.exceptions import RequestValidationError
from yaml import safe_load

from app.database import SessionFactory, get_session_factory
from app.repositories.sqlalchemy import BookingRepository
from app.routers import auth, bookings, equipment, health, resources
from app.routers.errors import (
    handle_api_error,
    handle_business_validation,
    handle_conflict,
    handle_forbidden,
    handle_not_found,
    handle_validation_error,
)
from app.schemas.errors import ApiError, BusinessValidationError, ConflictError, ForbiddenError, NotFoundError
from app.services.booking_expiry import run_booking_expiry


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[dict[str, SessionFactory]]:
    async with get_session_factory() as session_factory:
        expiry_task = create_task(run_booking_expiry(session_factory, BookingRepository))
        try:
            yield {"session_factory": session_factory}
        finally:
            expiry_task.cancel()
            with suppress(CancelledError):
                await expiry_task


def create_app() -> FastAPI:
    spec = Path(__file__).resolve().parents[1] / "openapi.yaml"
    contract = safe_load(spec.read_text(encoding="utf-8"))
    app = FastAPI(
        title="Бронирование переговорных", version=contract["info"]["version"], lifespan=lifespan
    )
    app.openapi = lambda: contract
    app.add_exception_handler(ApiError, handle_api_error)
    app.add_exception_handler(BusinessValidationError, handle_business_validation)
    app.add_exception_handler(ConflictError, handle_conflict)
    app.add_exception_handler(ForbiddenError, handle_forbidden)
    app.add_exception_handler(NotFoundError, handle_not_found)
    app.add_exception_handler(RequestValidationError, handle_validation_error)

    api = APIRouter(prefix="/api/v1")
    api.include_router(auth.router)
    api.include_router(resources.router)
    api.include_router(equipment.router)
    api.include_router(bookings.router)
    api.include_router(health.router)
    app.include_router(api)
    app.include_router(health.router)
    return app


app = create_app()
