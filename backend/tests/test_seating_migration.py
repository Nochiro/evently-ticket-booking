"""H01 T84: fresh migration, Phase 5 monetary history and safe downgrade behavior."""

from uuid import UUID

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from test_reserved_seating import reserved


def test_upgrade_preserves_phase5_bookings_and_no_metadata_drift(database):
    config = Config("alembic.ini")
    command.upgrade(config, "0004_bookings")
    identity = {"user": UUID(int=101), "event": UUID(int=102), "booking": UUID(int=103)}
    with database.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users (id,name,email,password_hash,role) VALUES "
                "(:user,'Migration fixture','migration@example.com','test-only-unused','customer')"
            ),
            identity,
        )
        connection.execute(
            text(
                "INSERT INTO events (id,event_code,name,venue,category,event_datetime,"
                "ticket_price,total_capacity,available_seats) VALUES "
                "(:event,'OLD','Old event','Hall','Music','2035-01-01T00:00:00Z',0.10,3,1)"
            ),
            identity,
        )
        connection.execute(
            text(
                "INSERT INTO bookings (id,user_id,event_id,tickets,unit_price_snapshot,"
                "total_price,booked_at,status,cancelled_at) VALUES "
                "(:booking,:user,:event,2,0.10,0.20,'2026-01-01T00:00:00Z','confirmed',NULL)"
            ),
            identity,
        )
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    command.check(config)
    with database.connect() as connection:
        assert tuple(
            connection.execute(
                text("SELECT seating_mode,seat_columns,total_capacity,available_seats FROM events")
            ).one()
        ) == ("general_admission", None, 3, 1)
        assert tuple(
            connection.execute(
                text(
                    "SELECT id,tickets,unit_price_snapshot::text,total_price::text,status "
                    "FROM bookings"
                )
            ).one()
        ) == (identity["booking"], 2, "0.10", "0.20", "confirmed")
        assert connection.scalar(text("SELECT count(*) FROM event_seats")) == 0
        assert connection.scalar(text("SELECT count(*) FROM booking_seats")) == 0
    command.downgrade(config, "0004_bookings")
    command.upgrade(config, "head")
    command.check(config)
    with database.connect() as connection:
        assert connection.scalar(text("SELECT id FROM bookings")) == identity["booking"]


def test_fresh_schema_matches_models_and_downgrade_refuses_reserved_history(event_client, database):
    client, admin, customer = event_client
    original = reserved(client, admin)
    booked = client.post(
        f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer
    )
    assert booked.status_code == 201
    config = Config("alembic.ini")
    command.check(config)
    with pytest.raises(RuntimeError, match="downgrade refused"):
        command.downgrade(config, "0004_bookings")
    with database.connect() as connection:
        assert (
            connection.scalar(text("SELECT version_num FROM alembic_version"))
            == "0005_reserved_seating"
        )
        assert connection.scalar(text("SELECT count(*) FROM booking_seats WHERE active")) == 1
