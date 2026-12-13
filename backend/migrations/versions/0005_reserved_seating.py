"""Add optional numbered seating without changing existing events or history."""

import sqlalchemy as sa
from alembic import op

revision = "0005_reserved_seating"
down_revision = "0004_bookings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "events",
        sa.Column(
            "seating_mode", sa.String(17), nullable=False, server_default="general_admission"
        ),
    )
    op.add_column("events", sa.Column("seat_columns", sa.Integer(), nullable=True))
    op.create_check_constraint(
        "ck_events_seating",
        "events",
        "(seating_mode = 'general_admission' AND seat_columns IS NULL) OR "
        "(seating_mode = 'reserved' AND seat_columns IS NOT NULL "
        "AND seat_columns BETWEEN 1 AND 40 AND total_capacity <= 2000)",
    )
    op.create_unique_constraint("uq_bookings_event_identity", "bookings", ["id", "event_id"])
    op.create_table(
        "event_seats",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column(
            "event_id", sa.UUID(), sa.ForeignKey("events.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("seat_number", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(12), nullable=False),
        sa.UniqueConstraint("event_id", "position", name="uq_event_seats_position"),
        sa.UniqueConstraint("event_id", "label", name="uq_event_seats_label"),
        sa.UniqueConstraint("id", "event_id", name="uq_event_seats_identity"),
        sa.CheckConstraint(
            "position > 0 AND row_number > 0 AND seat_number > 0", name="ck_event_seats_position"
        ),
    )
    op.create_table(
        "booking_seats",
        sa.Column("booking_id", sa.UUID(), primary_key=True),
        sa.Column("seat_id", sa.UUID(), primary_key=True),
        sa.Column("event_id", sa.UUID(), nullable=False),
        sa.Column("label", sa.String(12), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["booking_id", "event_id"],
            ["bookings.id", "bookings.event_id"],
            ondelete="RESTRICT",
            name="fk_booking_seats_booking",
        ),
        sa.ForeignKeyConstraint(
            ["seat_id", "event_id"],
            ["event_seats.id", "event_seats.event_id"],
            ondelete="RESTRICT",
            name="fk_booking_seats_event_seat",
        ),
    )
    op.create_index(
        "uq_booking_seats_active",
        "booking_seats",
        ["seat_id"],
        unique=True,
        postgresql_where=sa.text("active"),
    )


def downgrade() -> None:
    # Never erase enhancement identities/history when selecting the GA fallback.
    if op.get_bind().scalar(
        sa.text("SELECT EXISTS(SELECT 1 FROM events WHERE seating_mode = 'reserved')")
    ):
        raise RuntimeError("Reserved events must be retained; downgrade refused.")
    op.drop_table("booking_seats")
    op.drop_table("event_seats")
    op.drop_constraint("uq_bookings_event_identity", "bookings", type_="unique")
    op.drop_constraint("ck_events_seating", "events", type_="check")
    op.drop_column("events", "seat_columns")
    op.drop_column("events", "seating_mode")
