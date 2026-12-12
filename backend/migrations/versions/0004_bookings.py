"""Retain booking ownership, exact monetary snapshots and cancellation history."""

import sqlalchemy as sa
from alembic import op

revision = "0004_bookings"
down_revision = "0003_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "bookings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("event_id", sa.UUID(), nullable=False),
        sa.Column("tickets", sa.Integer(), nullable=False),
        sa.Column("unit_price_snapshot", sa.Numeric(10, 2), nullable=False),
        sa.Column("total_price", sa.Numeric(20, 2), nullable=False),
        sa.Column("booked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(9), nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="RESTRICT"),
        sa.CheckConstraint("tickets > 0", name="ck_bookings_tickets"),
        sa.CheckConstraint(
            "unit_price_snapshot BETWEEN 0 AND 99999999.99", name="ck_bookings_unit_price"
        ),
        sa.CheckConstraint(
            "total_price BETWEEN 0 AND 999999999999999999.99 "
            "AND total_price = unit_price_snapshot * tickets",
            name="ck_bookings_total",
        ),
        sa.CheckConstraint(
            "(status = 'confirmed' AND cancelled_at IS NULL) OR "
            "(status = 'cancelled' AND cancelled_at IS NOT NULL AND cancelled_at >= booked_at)",
            name="ck_bookings_status",
        ),
    )
    op.create_index("ix_bookings_user_date", "bookings", ["user_id", "booked_at"])
    op.create_index("ix_bookings_event_status", "bookings", ["event_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_bookings_event_status", table_name="bookings")
    op.drop_index("ix_bookings_user_date", table_name="bookings")
    op.drop_table("bookings")
