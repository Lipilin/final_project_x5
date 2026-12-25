from datetime import timedelta

from app.schemas.enums import BookingStatus


ACTIVE_STATUSES = (BookingStatus.PENDING.value, BookingStatus.CONFIRMED.value)
MAX_ACTIVE_BOOKINGS = 5
CONFIRMATION_TIMEOUT = timedelta(minutes=15)
ACCESS_TOKEN_TTL = timedelta(hours=1)
