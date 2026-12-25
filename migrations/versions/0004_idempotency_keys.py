from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


revision = "0004_idempotency_keys"
down_revision = "0003_bookings"


def upgrade() -> None:
    op.create_table(
        "idempotency_keys",
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("key", sa.Uuid(), primary_key=True),
        sa.Column("booking_id", sa.BigInteger(), sa.ForeignKey("bookings.id"), nullable=False),
        sa.Column("request_payload", JSONB(), nullable=False),
        sa.Column("booking_response", JSONB(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("idempotency_keys")
