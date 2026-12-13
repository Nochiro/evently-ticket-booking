"""R01/R06-R08 T40/T42/T45: migrated PostgreSQL schema and all mandatory APIs."""

from uuid import UUID

from alembic import command
from alembic.config import Config
from event_helpers import NOW
from sqlalchemy import Engine, insert, inspect, text

from app.events.model import Event
from app.main import create_app
from app.users import User


def test_upgrade_from_phase3_preserves_data_and_matches_metadata(database: Engine):
    config = Config("alembic.ini")
    command.upgrade(config, "0003_events")
    user_id, event_id = UUID(int=101), UUID(int=102)
    with database.begin() as connection:
        connection.execute(
            insert(User).values(
                id=user_id,
                name="Migration fixture",
                email="migration@example.com",
                password_hash="unused-test-hash",
                role="customer",
            )
        )
        connection.execute(
            insert(Event).values(
                id=event_id,
                event_code="MIGRATION",
                name="Fixture",
                venue="Test hall",
                category="Music",
                event_datetime=NOW,
                ticket_price="0.10",
                total_capacity=5,
                available_seats=5,
            )
        )
    command.upgrade(config, "head")
    command.check(config)
    schema = inspect(database)
    columns = {column["name"]: column for column in schema.get_columns("bookings")}
    assert set(columns) == {
        "id",
        "user_id",
        "event_id",
        "tickets",
        "unit_price_snapshot",
        "total_price",
        "booked_at",
        "status",
        "cancelled_at",
    }
    assert columns["unit_price_snapshot"]["type"].precision == 10
    assert columns["total_price"]["type"].precision == 20
    assert columns["unit_price_snapshot"]["type"].scale == columns["total_price"]["type"].scale == 2
    assert columns["booked_at"]["type"].timezone and columns["cancelled_at"]["type"].timezone
    assert {column["name"] for column in columns.values() if column["nullable"]} == {"cancelled_at"}
    assert {fk["referred_table"] for fk in schema.get_foreign_keys("bookings")} == {
        "users",
        "events",
    }
    assert all(
        fk["options"]["ondelete"] == "RESTRICT" for fk in schema.get_foreign_keys("bookings")
    )
    assert {index["name"] for index in schema.get_indexes("bookings")} == {
        "ix_bookings_user_date",
        "ix_bookings_event_status",
        "uq_bookings_event_identity",
    }
    command.downgrade(config, "0003_events")
    command.upgrade(config, "head")
    with database.connect() as connection:
        assert connection.scalar(text("SELECT id FROM users")) == user_id
        assert connection.scalar(text("SELECT id FROM events")) == event_id
        assert connection.scalar(text("SELECT available_seats FROM events")) == 5
        assert connection.scalar(text("SELECT count(*) FROM bookings")) == 0
        assert (
            connection.scalar(text("SELECT version_num FROM alembic_version"))
            == "0005_reserved_seating"
        )


def test_all_eleven_mandatory_paths_and_booking_dtos_are_documented():
    schema = create_app().openapi()
    mandatory = {
        "/api/auth/register": "post",
        "/api/auth/login": "post",
        "/api/events": "get post",
        "/api/events/search": "get",
        "/api/events/{id}": "put delete",
        "/api/events/{id}/add-seats": "post",
        "/api/events/{id}/book": "post",
        "/api/bookings/me": "get",
        "/api/bookings/{id}/cancel": "post",
    }
    assert sum(len(methods.split()) for methods in mandatory.values()) == 11
    for path, methods in mandatory.items():
        for method in methods.split():
            assert method in schema["paths"][path]
    for path, method, success in [
        ("/api/events/{id}/book", "post", "201"),
        ("/api/bookings/me", "get", "200"),
        ("/api/bookings/{id}/cancel", "post", "200"),
    ]:
        operation = schema["paths"][path][method]
        assert operation["security"] == [{"HTTPBearer": []}]
        assert success in operation["responses"]
        for status in ("401", "404", "409", "422", "500", "503"):
            assert operation["responses"][status]["content"]["application/json"]["schema"] == {
                "$ref": "#/components/schemas/ErrorResponse"
            }
    request = schema["components"]["schemas"]["BookRequest"]
    assert request["additionalProperties"] is False
    assert request["required"] == ["tickets"]
    assert request["properties"]["tickets"]["type"] == "integer"
    assert request["properties"]["tickets"]["exclusiveMinimum"] == 0
    fields = schema["components"]["schemas"]["BookingResponse"]["properties"]
    assert fields["unit_price_snapshot"]["type"] == fields["total_price"]["type"] == "string"
    assert not {"password", "password_hash", "email"} & fields.keys()
    assert set(schema["components"]["schemas"]["EventSummary"]["properties"]) == {
        "id",
        "event_code",
        "name",
        "venue",
        "category",
        "event_datetime",
    }
