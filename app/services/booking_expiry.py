import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy.exc import SQLAlchemyError

from app.constants import CONFIRMATION_TIMEOUT
from app.database import SessionFactory
from app.repositories.protocols import BookingRepositoryFactory


logger = logging.getLogger(__name__)
EXPIRY_CHECK_INTERVAL = 5


async def run_booking_expiry(
    session_factory: SessionFactory, bookings: BookingRepositoryFactory
) -> None:
    while True:
        try:
            async with session_factory.begin() as session:
                await bookings(session).cancel_expired_pending(
                    created_before=datetime.now(UTC) - CONFIRMATION_TIMEOUT
                )
        except SQLAlchemyError:
            logger.exception("Не удалось отменить просроченные брони")
        await asyncio.sleep(EXPIRY_CHECK_INTERVAL)
