from enum import StrEnum


class BookingStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class EquipmentType(StrEnum):
    PROJECTOR = "projector"
    WHITEBOARD = "whiteboard"
    VIDEO_CONFERENCING = "video_conferencing"
