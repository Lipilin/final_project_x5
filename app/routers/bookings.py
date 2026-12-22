from typing import Annotated

from fastapi import APIRouter, Query, Request, Response

from app.routers.dependencies import CurrentUser, Service
from app.routers.errors import ApiError
from app.schemas.parameters import BookingListQuery, IdempotencyKey, PathId
from app.schemas.requests import CreateBookingRequest
from app.schemas.responses import Booking, BookingList


router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("")
async def list_bookings(
    query: Annotated[BookingListQuery, Query()], user: CurrentUser, service: Service
) -> BookingList:
    if query.sort not in {"starts_at", "-starts_at", "created_at", "-created_at"}:
        raise ApiError(400, "INVALID_REQUEST", "Недопустимое значение параметра sort")
    query.limit = min(query.limit, 100)
    return await service.list_bookings(user.id, query)


@router.post("", status_code=201)
async def create_booking(
    payload: CreateBookingRequest,
    key: IdempotencyKey,
    request: Request,
    response: Response,
    user: CurrentUser,
    service: Service,
) -> Booking:
    booking = await service.create_booking(user.id, key, payload)
    response.headers["Location"] = request.url_for("get_booking", booking_id=booking.id).path
    return booking


@router.get("/{booking_id}")
async def get_booking(booking_id: PathId, user: CurrentUser, service: Service) -> Booking:
    return await service.get_booking(user.id, booking_id)


@router.post("/{booking_id}/confirm")
async def confirm_booking(booking_id: PathId, user: CurrentUser, service: Service) -> Booking:
    return await service.confirm_booking(user.id, booking_id)


@router.post("/{booking_id}/cancel")
async def cancel_booking(booking_id: PathId, user: CurrentUser, service: Service) -> Booking:
    return await service.cancel_booking(user.id, booking_id)
