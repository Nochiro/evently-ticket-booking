"""R06/R07 T25-T31/T40: book exact quantities and retain private monetary history."""

import json
from datetime import timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from booking_helpers import assert_inventory, book
from event_helpers import ADMIN_ID, CUSTOMER_ID, NOW, create_event
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.main import create_app


@pytest.mark.parametrize("tickets", [1, 3, 10])
def test_booking_is_committed_with_exact_snapshots(event_client, database: Engine, tickets):
    client, admin, customer = event_client
    event = create_event(client, admin, ticket_price="0.10")
    result = book(client, customer, event["id"], tickets)
    assert UUID(result["id"])
    assert result == {
        "id": result["id"],
        "user_id": str(CUSTOMER_ID),
        "event_id": event["id"],
        "event": {
            key: event[key]
            for key in ("id", "event_code", "name", "venue", "category", "event_datetime")
        },
        "tickets": tickets,
        "unit_price_snapshot": "0.10",
        "total_price": format(Decimal("0.10") * tickets, ".2f"),
        "currency": "INR",
        "booked_at": "2030-01-01T00:00:00Z",
        "status": "confirmed",
        "cancelled_at": None,
        "seats": [],
    }
    rows = assert_inventory(database, event["id"], capacity=10, available=10 - tickets)
    assert len(rows) == 1
    assert str(rows[0]["id"]) == result["id"]
    assert str(rows[0]["user_id"]) == str(CUSTOMER_ID)
    assert rows[0]["booked_at"] == NOW
    assert client.get("/api/bookings/me", headers=customer).json() == [result]


@pytest.mark.parametrize("tickets", [0, -1, 1.5, 2.0, True, False, "2", None, 2147483648, [], {}])
def test_invalid_ticket_quantities_never_write(event_client, database: Engine, tickets):
    client, admin, customer = event_client
    event = create_event(client, admin)
    response = client.post(
        f"/api/events/{event['id']}/book", json={"tickets": tickets}, headers=customer
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert_inventory(database, event["id"], capacity=10, available=10)


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"tickets": 1, "user_id": str(ADMIN_ID)},
        {"tickets": 1, "total_price": "0.00"},
        {"tickets": 1, "unit_price_snapshot": "0.00"},
        {"tickets": 1, "status": "cancelled"},
        {"tickets": 1, "event_id": str(uuid4())},
    ],
)
def test_protected_or_missing_booking_fields_rejected(event_client, database: Engine, body):
    client, admin, customer = event_client
    event = create_event(client, admin)
    assert (
        client.post(f"/api/events/{event['id']}/book", json=body, headers=customer).status_code
        == 422
    )
    assert_inventory(database, event["id"], capacity=10, available=10)


@pytest.mark.parametrize("body", ['{"tickets": 2e0}', '{"tickets": 2.0}', '{"tickets": NaN}', "{"])
def test_malformed_json_or_noninteger_numeric_tokens(event_client, body):
    client, admin, customer = event_client
    event = create_event(client, admin)
    response = client.post(
        f"/api/events/{event['id']}/book",
        content=body,
        headers={**customer, "Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_booking_requires_json(event_client):
    client, admin, customer = event_client
    event = create_event(client, admin)
    response = client.post(
        f"/api/events/{event['id']}/book",
        content=json.dumps({"tickets": 1}),
        headers={**customer, "Content-Type": "text/plain"},
    )
    assert response.status_code == 415


@pytest.mark.parametrize("seats,tickets", [(0, 1), (10, 11)])
def test_insufficient_inventory_is_conflict(event_client, database: Engine, seats, tickets):
    client, admin, customer = event_client
    event = create_event(client, admin, available_seats=seats)
    response = client.post(
        f"/api/events/{event['id']}/book", json={"tickets": tickets}, headers=customer
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INSUFFICIENT_SEATS"
    assert_inventory(database, event["id"], capacity=seats, available=seats)


@pytest.mark.parametrize("delta,status", [(-1, 201), (0, 409), (1, 409)])
def test_start_boundary_and_priority(event_client, database: Engine, delta, status):
    client, admin, customer = event_client
    event = create_event(client, admin, event_datetime=(NOW + timedelta(seconds=1)).isoformat())
    client.app.state.clock = lambda session: NOW + timedelta(seconds=1, microseconds=delta)
    response = client.post(
        f"/api/events/{event['id']}/book", json={"tickets": 10}, headers=customer
    )
    assert response.status_code == status
    if status == 409:
        assert response.json()["error"]["code"] == "EVENT_STARTED"
    assert_inventory(database, event["id"], capacity=10, available=0 if status == 201 else 10)


def test_started_takes_priority_over_sold_out(event_client):
    client, admin, customer = event_client
    event = create_event(client, admin, available_seats=0)
    client.app.state.clock = lambda session: NOW + timedelta(days=3)
    response = client.post(f"/api/events/{event['id']}/book", json={"tickets": 1}, headers=customer)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EVENT_STARTED"


@pytest.mark.parametrize("event_id,status", [(str(uuid4()), 404), ("not-a-uuid", 422)])
def test_missing_or_invalid_event(event_client, event_id, status):
    client, _, customer = event_client
    assert (
        client.post(
            f"/api/events/{event_id}/book", json={"tickets": 1}, headers=customer
        ).status_code
        == status
    )


@pytest.mark.parametrize("price", ["0.00", "99999999.99"])
def test_maximum_quantity_and_total_fit_database(event_client, database: Engine, price):
    client, admin, customer = event_client
    event = create_event(client, admin, available_seats=2147483647, ticket_price=price)
    result = book(client, customer, event["id"], 2147483647)
    assert result["total_price"] == format(Decimal(price) * 2147483647, ".2f")
    assert_inventory(database, event["id"], capacity=2147483647, available=0)


def test_history_is_private_persistent_ordered_and_has_current_metadata(
    event_client, database: Engine
):
    client, admin, customer = event_client
    event = create_event(client, admin, ticket_price="0.10")
    first = book(client, customer, event["id"], 3)
    second = book(client, customer, event["id"], 2)
    book(client, admin, event["id"])
    assert (
        client.put(
            f"/api/events/{event['id']}",
            json={"ticket_price": "99.99", "name": "New name"},
            headers=admin,
        ).status_code
        == 200
    )
    # Restart the API, preserving committed data and authentication on the same PG database.
    with TestClient(create_app(), raise_server_exceptions=False) as restarted:
        history = restarted.get("/api/bookings/me", headers=customer)
        assert history.status_code == 200
        assert [row["id"] for row in history.json()] == sorted([first["id"], second["id"]])
        for row in history.json():
            assert row["unit_price_snapshot"] == "0.10"
            assert row["event"]["name"] == "New name"
            assert "email" not in row and "password_hash" not in row
        assert len(restarted.get("/api/bookings/me", headers=admin).json()) == 1
    client.app.state.clock = lambda session: NOW + timedelta(days=5)
    assert len(client.get("/api/bookings/me", headers=customer).json()) == 2
    assert_inventory(database, event["id"], capacity=10, available=4)


def test_empty_history_and_descending_booking_time(event_client):
    client, admin, customer = event_client
    assert client.get("/api/bookings/me", headers=customer).json() == []
    event = create_event(client, admin)
    first = book(client, customer, event["id"])
    client.app.state.clock = lambda session: NOW + timedelta(hours=1)
    second = book(client, customer, event["id"])
    assert [row["id"] for row in client.get("/api/bookings/me", headers=customer).json()] == [
        second["id"],
        first["id"],
    ]


@pytest.mark.parametrize(
    "method,path,body",
    [("POST", f"/api/events/{uuid4()}/book", {"tickets": 1}), ("GET", "/api/bookings/me", None)],
)
def test_booking_routes_require_authentication(event_client, method, path, body):
    client, _, _ = event_client
    response = client.request(method, path, json=body)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "assignment",
    [
        "tickets = 0",
        "tickets = -1",
        "unit_price_snapshot = -0.01",
        "unit_price_snapshot = 'NaN'",
        "unit_price_snapshot = 'Infinity'",
        "total_price = -1",
        "total_price = 'NaN'",
        "total_price = total_price + 0.01",
        "status = 'pending'",
        "status = 'cancelled'",
        "cancelled_at = booked_at",
        "status = 'cancelled', cancelled_at = booked_at - interval '1 second'",
        f"event_id = '{uuid4()}'",
        f"user_id = '{uuid4()}'",
    ],
)
def test_postgresql_booking_constraints(event_client, database: Engine, assignment):
    from sqlalchemy.exc import DataError, IntegrityError

    client, admin, customer = event_client
    event = create_event(client, admin)
    book(client, customer, event["id"])
    expected_error = DataError if "Infinity" in assignment else IntegrityError
    with pytest.raises(expected_error), database.begin() as connection:
        connection.execute(text("UPDATE bookings SET " + assignment))
    assert_inventory(database, event["id"], capacity=10, available=9)


@pytest.mark.parametrize("table,key", [("events", "event_id"), ("users", "user_id")])
def test_foreign_keys_restrict_deletion_of_history(event_client, database: Engine, table, key):
    from sqlalchemy.exc import IntegrityError

    client, admin, customer = event_client
    event = create_event(client, admin)
    booking = book(client, customer, event["id"])
    with pytest.raises(IntegrityError), database.begin() as connection:
        connection.execute(text(f"DELETE FROM {table} WHERE id = :id"), {"id": booking[key]})
    assert_inventory(database, event["id"], capacity=10, available=9)
