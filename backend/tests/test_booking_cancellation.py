"""R08 T32-T34: original-owner cancellation restores inventory once and retains history."""

from datetime import timedelta
from uuid import uuid4

import pytest
from booking_helpers import assert_inventory, book
from event_helpers import NOW, create_event
from sqlalchemy import Engine


def test_owner_cancellation_is_committed_retains_price_and_restores_exact_quantity(
    event_client, database: Engine
):
    client, admin, customer = event_client
    event = create_event(client, admin, ticket_price="0.10")
    first = book(client, customer, event["id"], 3)
    second = book(client, customer, event["id"], 2)
    client.app.state.clock = lambda session: NOW + timedelta(hours=1)
    response = client.post(f"/api/bookings/{first['id']}/cancel", headers=customer)
    assert response.status_code == 200
    cancelled = response.json()
    assert cancelled == {**first, "status": "cancelled", "cancelled_at": "2030-01-01T01:00:00Z"}
    rows = assert_inventory(database, event["id"], capacity=10, available=8)
    assert len(rows) == 2
    assert {row["id"] for row in client.get("/api/bookings/me", headers=customer).json()} == {
        first["id"],
        second["id"],
    }
    again = client.post(f"/api/bookings/{first['id']}/cancel", headers=customer)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "ALREADY_CANCELLED"
    assert_inventory(database, event["id"], capacity=10, available=8)


@pytest.mark.parametrize("owner", ["customer", "admin"])
def test_admin_role_has_no_cancellation_ownership_override(event_client, database: Engine, owner):
    client, admin, customer = event_client
    event = create_event(client, admin)
    owner_headers, other_headers = (customer, admin) if owner == "customer" else (admin, customer)
    booking = book(client, owner_headers, event["id"])
    denied = client.post(f"/api/bookings/{booking['id']}/cancel", headers=other_headers)
    missing = client.post(f"/api/bookings/{uuid4()}/cancel", headers=other_headers)
    assert denied.status_code == missing.status_code == 404
    assert denied.json() == missing.json()
    assert_inventory(database, event["id"], capacity=10, available=9)


@pytest.mark.parametrize("offset,status", [(-1, 200), (0, 409), (1, 409)])
def test_cancel_boundary_is_strictly_before_start(event_client, database: Engine, offset, status):
    client, admin, customer = event_client
    start = NOW + timedelta(seconds=1)
    event = create_event(client, admin, event_datetime=start.isoformat())
    booking = book(client, customer, event["id"], 10)
    client.app.state.clock = lambda session: start + timedelta(microseconds=offset)
    response = client.post(f"/api/bookings/{booking['id']}/cancel", headers=customer)
    assert response.status_code == status
    if status == 409:
        assert response.json()["error"]["code"] == "EVENT_STARTED"
    assert_inventory(database, event["id"], capacity=10, available=10 if status == 200 else 0)


def test_already_cancelled_has_priority_after_start(event_client, database: Engine):
    client, admin, customer = event_client
    event = create_event(client, admin)
    booking = book(client, customer, event["id"])
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=customer).status_code == 200
    client.app.state.clock = lambda session: NOW + timedelta(days=4)
    response = client.post(f"/api/bookings/{booking['id']}/cancel", headers=customer)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ALREADY_CANCELLED"
    assert_inventory(database, event["id"], capacity=10, available=10)


def test_cancel_authentication_precedes_lookup(event_client):
    client, _, _ = event_client
    response = client.post(f"/api/bookings/{uuid4()}/cancel")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_invalid_booking_identifier(event_client):
    client, _, customer = event_client
    assert client.post("/api/bookings/not-a-uuid/cancel", headers=customer).status_code == 422


def test_other_owner_cannot_be_selected_by_query_or_body(event_client):
    client, admin, customer = event_client
    event = create_event(client, admin)
    booking = book(client, customer, event["id"])
    assert (
        client.get(f"/api/bookings/me?user_id={booking['user_id']}", headers=admin).status_code
        == 422
    )
    denied = client.post(
        f"/api/bookings/{booking['id']}/cancel", json={"user_id": booking["user_id"]}, headers=admin
    )
    assert denied.status_code == 404
