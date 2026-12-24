from alembic import op
import sqlalchemy as sa


revision = "0006_resource_equipment"
down_revision = "0005_access_tokens"


def upgrade() -> None:
    op.create_table(
        "resource_equipment",
        sa.Column("resource_id", sa.BigInteger(), sa.ForeignKey("resources.id"), primary_key=True),
        sa.Column("kind", sa.String(32), primary_key=True),
    )


def downgrade() -> None:
    op.drop_table("resource_equipment")
