"""R04/R05: T07/T09/T15-T18/T40/T42, real PostgreSQL event creation."""

import json
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from uuid import UUID

import pytest
from event_helpers import EVENT, create_event
from sqlalchemy import Engine, event, text
from sqlalchemy.exc import IntegrityError


def test_admin_creates_persistent_normalized_event(event_client, database: Engine):
    client, admin, _ = event_client
    body = create_event(client, admin)
    assert set(body) == {
        "id",
        "event_code",
        "name",
        "venue",
        "category",
        "description",
        "event_datetime",
        "ticket_price",
        "currency",
        "total_capacity",
        "available_seats",
        "created_at",
        "updated_at",
        "seating_mode",
        "seat_columns",
    }
    UUID(body["id"])
    assert body["event_code"] == "EVENING-1"
    assert (body["name"], body["venue"], body["category"]) == (
        "Evening Concert",
        "Paper Hall",
        "Music",
    )
    assert body["event_datetime"] == "2030-01-02T12:30:00Z"
    assert body["ticket_price"] == "125.50"
    assert body["currency"] == "INR"
    assert body["description"] is None
    assert body["total_capacity"] == body["available_seats"] == 10
    assert body["created_at"].endswith("Z") and body["updated_at"].endswith("Z")
    with database.connect() as connection:
        row = connection.execute(text("SELECT * FROM events")).mappings().one()
        assert str(row["id"]) == body["id"]
        assert row["ticket_price"] == Decimal("125.50")


def test_create_requires_auth_and_current_admin(event_client):
    client, admin, customer = event_client
    assert client.post("/api/events", json=EVENT).status_code == 401
    assert client.post("/api/events", json=EVENT, headers=customer).status_code == 403
    assert (
        client.post("/api/events", json={"unknown": "field"}, headers=customer).status_code == 403
    )


@pytest.mark.parametrize(
    "change",
    [
        {"event_code": " "},
        {"event_code": "x" * 41},
        {"event_code": "a\nb"},
        {"event_code": "a\x00b"},
        {"event_code": "a\u200bb"},
        {"event_code": True},
        {"event_code": "ß" * 21},
        {"name": " "},
        {"name": "x" * 161},
        {"name": 12},
        {"venue": " "},
        {"venue": "x" * 201},
        {"category": " "},
        {"category": "x" * 61},
        {"description": "x" * 5001},
        {"description": 12},
        {"event_datetime": "2030-01-02T12:30:00"},
        {"event_datetime": 1893587400},
        {"event_datetime": "not-a-date"},
        {"event_datetime": "2030-01-01T00:00:00Z"},
        {"event_datetime": "2029-12-31T23:59:59Z"},
        {"ticket_price": True},
        {"ticket_price": None},
        {"ticket_price": "-1"},
        {"ticket_price": -1},
        {"ticket_price": "1.001"},
        {"ticket_price": "1e2"},
        {"ticket_price": "+1.00"},
        {"ticket_price": " 1.00 "},
        {"ticket_price": "NaN"},
        {"ticket_price": "Infinity"},
        {"ticket_price": "100000000.00"},
        {"available_seats": -1},
        {"available_seats": True},
        {"available_seats": 2.0},
        {"available_seats": 1.5},
        {"available_seats": "2"},
        {"available_seats": None},
        {"available_seats": 2147483648},
        {"total_capacity": 99},
        {"id": "chosen"},
        {"created_at": "chosen"},
        {"updated_at": "chosen"},
        {"owner_id": "chosen"},
    ],
)
def test_invalid_creation_does_not_write(event_client, database: Engine, change):
    client, admin, _ = event_client
    response = client.post("/api/events", json={**EVENT, **change}, headers=admin)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 0


@pytest.mark.parametrize("field", list(EVENT))
def test_missing_creation_fields(event_client, field):
    client, admin, _ = event_client
    body = {key: value for key, value in EVENT.items() if key != field}
    assert client.post("/api/events", json=body, headers=admin).status_code == 422


@pytest.mark.parametrize("code", ["straße / 夏 #1", "!", "ß" * 20])
def test_printable_unicode_code_is_normalized_before_length_check(event_client, code):
    client, admin, _ = event_client
    assert create_event(client, admin, event_code=code)["event_code"] == code.upper()


@pytest.mark.parametrize("price", ["0", "0.10", "1e2", "1.25e1", "99999999.99"])
def test_numeric_tokens_are_exact_decimals(event_client, price):
    client, admin, _ = event_client
    body = json.dumps({**EVENT, "ticket_price": "PRICE"}).replace('"PRICE"', price)
    response = client.post(
        "/api/events", content=body, headers={**admin, "Content-Type": "application/json"}
    )
    assert response.status_code == 201
    assert response.json()["ticket_price"] == format(Decimal(price), ".2f")


@pytest.mark.parametrize(
    "price", ["0.10000000000000000001", "99999999.990000001", "1e-3", "1e100", "NaN", "Infinity"]
)
def test_numeric_precision_cannot_be_lost_to_float_parsing(event_client, price):
    client, admin, _ = event_client
    body = json.dumps({**EVENT, "ticket_price": "PRICE"}).replace('"PRICE"', price)
    response = client.post(
        "/api/events", content=body, headers={**admin, "Content-Type": "application/json"}
    )
    assert response.status_code == 422


@pytest.mark.parametrize("seats", [0, 2147483647])
def test_initial_seat_boundaries(event_client, seats):
    client, admin, _ = event_client
    body = create_event(client, admin, available_seats=seats)
    assert body["available_seats"] == body["total_capacity"] == seats


def test_duplicate_code_is_conflict(event_client, database: Engine):
    client, admin, _ = event_client
    create_event(client, admin)
    response = client.post("/api/events", json={**EVENT, "event_code": "EVENING-1"}, headers=admin)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EVENT_CODE_EXISTS"
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 1


def test_concurrent_duplicate_creations_have_one_committed_winner(event_client, database: Engine):
    client, admin, _ = event_client
    barrier = Barrier(2, timeout=10)
    pids = []

    def synchronize(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO events"):
            pids.append(connection.connection.driver_connection.info.backend_pid)
            barrier.wait()

    engine = client.app.state.database.engine
    event.listen(engine, "before_cursor_execute", synchronize)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = [
                pool.submit(client.post, "/api/events", json=EVENT, headers=admin) for _ in range(2)
            ]
            assert sorted(future.result(timeout=20).status_code for future in responses) == [
                201,
                409,
            ]
    finally:
        event.remove(engine, "before_cursor_execute", synchronize)
    assert len(set(pids)) == 2
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 1


@pytest.mark.parametrize(
    "assignment",
    [
        "total_capacity = -1",
        "available_seats = -1",
        "available_seats = total_capacity + 1",
        "ticket_price = -0.01",
        "ticket_price = 'NaN'",
        "event_code = 'lower'",
        "event_code = ' PADDED '",
        "event_code = ''",
        "name = ''",
    ],
)
def test_database_constraints_reject_invalid_event_state(
    event_client, database: Engine, assignment
):
    client, admin, _ = event_client
    create_event(client, admin)
    with pytest.raises(IntegrityError), database.begin() as connection:
        connection.execute(text("UPDATE events SET " + assignment))


def test_database_unique_code_constraint(event_client, database: Engine):
    client, admin, _ = event_client
    create_event(client, admin)
    with pytest.raises(IntegrityError), database.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO events SELECT gen_random_uuid(), event_code, name, venue, "
                "category, description, event_datetime, ticket_price, total_capacity, "
                "available_seats, created_at, updated_at FROM events"
            )
        )
