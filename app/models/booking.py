from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, Index, String, false, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.resource import Resource
    from app.models.user import User


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        Index("ix_bookings_user_start", "user_id", "starts_at", "id"),
        Index("ix_bookings_user_created", "user_id", "created_at", "id"),
        Index("ix_bookings_user_room_start", "user_id", "resource_id", "starts_at", "id"),
        Index(
            "ix_bookings_active_user_end",
            "user_id",
            "ends_at",
            postgresql_where=text("status IN ('pending', 'confirmed')"),
        ),
        Index(
            "ix_bookings_pending_created",
            "created_at",
            postgresql_where=text("status = 'pending'"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    resource_id: Mapped[int] = mapped_column(ForeignKey("resources.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(9), server_default="pending")
    comment: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    calendar_data_stale: Mapped[bool] = mapped_column(server_default=false())

    resource: Mapped["Resource"] = relationship(back_populates="bookings")
    user: Mapped["User"] = relationship(back_populates="bookings")
