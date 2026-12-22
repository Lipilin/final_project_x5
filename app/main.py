from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.exceptions import RequestValidationError
from yaml import safe_load

from app.routers import auth, bookings, health, resources
from app.routers.errors import ApiError, handle_api_error, handle_validation_error


def create_app() -> FastAPI:
    spec = Path(__file__).resolve().parents[1] / "openapi.yaml"
    contract = safe_load(spec.read_text(encoding="utf-8"))
    app = FastAPI(title="Бронирование переговорных", version=contract["info"]["version"])
    app.openapi = lambda: contract
    app.add_exception_handler(ApiError, handle_api_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)

    api = APIRouter(prefix="/api/v1")
    api.include_router(auth.router)
    api.include_router(resources.router)
    api.include_router(bookings.router)
    api.include_router(health.router)
    app.include_router(api)
    app.include_router(health.router, include_in_schema=False)
    return app


app = create_app()
