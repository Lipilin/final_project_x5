from alembic import op
from sqlalchemy import text


revision = "0008_booking_indexes"
down_revision = "0007_bookings_no_overlap"


def upgrade() -> None:
    op.create_index("ix_bookings_user_start", "bookings", ["user_id", "starts_at", "id"])
    op.create_index("ix_bookings_user_created", "bookings", ["user_id", "created_at", "id"])
    op.create_index(
        "ix_bookings_user_room_start", "bookings", ["user_id", "resource_id", "starts_at", "id"]
    )
    op.create_index(
        "ix_bookings_active_user_end",
        "bookings",
        ["user_id", "ends_at"],
        postgresql_where=text("status IN ('pending', 'confirmed')"),
    )
    op.create_index(
        "ix_bookings_pending_created",
        "bookings",
        ["created_at"],
        postgresql_where=text("status = 'pending'"),
    )


def downgrade() -> None:
    op.drop_index("ix_bookings_pending_created", table_name="bookings")
    op.drop_index("ix_bookings_active_user_end", table_name="bookings")
    op.drop_index("ix_bookings_user_room_start", table_name="bookings")
    op.drop_index("ix_bookings_user_created", table_name="bookings")
    op.drop_index("ix_bookings_user_start", table_name="bookings")
