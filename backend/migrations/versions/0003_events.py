"""Persist events with exact prices, normalized identities and bounded inventory."""

import sqlalchemy as sa
from alembic import op

revision = "0003_events"
down_revision = "0002_users"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "events",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("event_code", sa.String(40), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("venue", sa.String(200), nullable=False),
        sa.Column("category", sa.String(60), nullable=False),
        sa.Column("description", sa.String(5000)),
        sa.Column("event_datetime", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ticket_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("total_capacity", sa.Integer(), nullable=False),
        sa.Column("available_seats", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_code", name="uq_events_code"),
        sa.CheckConstraint("total_capacity >= 0", name="ck_events_capacity"),
        sa.CheckConstraint(
            "available_seats >= 0 AND available_seats <= total_capacity", name="ck_events_inventory"
        ),
        sa.CheckConstraint("ticket_price BETWEEN 0 AND 99999999.99", name="ck_events_price"),
        sa.CheckConstraint(
            "event_code = upper(btrim(event_code)) AND char_length(event_code) > 0 "
            "AND event_code !~ '[[:cntrl:]]'",
            name="ck_events_code_normalized",
        ),
        sa.CheckConstraint(
            "char_length(btrim(name)) > 0 AND char_length(btrim(venue)) > 0 "
            "AND char_length(btrim(category)) > 0",
            name="ck_events_metadata",
        ),
    )
    op.create_index("ix_events_event_datetime", "events", ["event_datetime"])


def downgrade() -> None:
    op.drop_index("ix_events_event_datetime", table_name="events")
    op.drop_table("events")
