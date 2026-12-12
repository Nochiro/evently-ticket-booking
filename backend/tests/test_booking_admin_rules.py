"""R04/R06-R08 T20/T21/T24/T37-T41: history guards and both admin race orders."""

from datetime import timedelta
from decimal import Decimal

import pytest
from booking_helpers import api_instances, assert_inventory, book, ordered_requests
from event_helpers import NOW, create_event
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError


def test_confirmed_booking_blocks_changed_schedule_but_allows_metadata_and_price(
    event_client, database: Engine
):
    client, admin, customer = event_client
    original = create_event(client, admin)
    booking = book(client, customer, original["id"], 2)
    before = client.get(f"/api/events/{original['id']}", headers=customer).json()
    denied = client.put(
        f"/api/events/{original['id']}",
        json={"name": "Must roll back", "event_datetime": "2030-02-01T00:00:00Z"},
        headers=admin,
    )
    assert denied.status_code == 409
    assert denied.json()["error"]["code"] == "SCHEDULE_LOCKED"
    assert client.get(f"/api/events/{original['id']}", headers=customer).json() == before
    allowed = client.put(
        f"/api/events/{original['id']}",
        json={
            "name": "New name",
            "ticket_price": "99.99",
            "event_datetime": original["event_datetime"],
        },
        headers=admin,
    )
    assert allowed.status_code == 200
    assert allowed.json()["available_seats"] == 8
    history = client.get("/api/bookings/me", headers=customer).json()
    assert history[0]["total_price"] == booking["total_price"]
    assert history[0]["event"]["name"] == "New name"
    assert_inventory(database, original["id"], capacity=10, available=8)


@pytest.mark.parametrize("cancelled", [False, True])
def test_any_booking_history_blocks_event_deletion(event_client, database: Engine, cancelled):
    client, admin, customer = event_client
    original = create_event(client, admin)
    booking = book(client, customer, original["id"])
    if cancelled:
        assert (
            client.post(f"/api/bookings/{booking['id']}/cancel", headers=customer).status_code
            == 200
        )
    response = client.delete(f"/api/events/{original['id']}", headers=admin)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EVENT_HAS_BOOKINGS"
    assert len(client.get("/api/bookings/me", headers=customer).json()) == 1
    assert_inventory(database, original["id"], capacity=10, available=10 if cancelled else 9)
    with pytest.raises(IntegrityError), database.begin() as connection:
        connection.execute(text("DELETE FROM events WHERE id = :id"), {"id": original["id"]})


def test_only_cancelled_history_allows_future_reschedule(event_client, database: Engine):
    client, admin, customer = event_client
    original = create_event(client, admin)
    booking = book(client, customer, original["id"])
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=customer).status_code == 200
    response = client.put(
        f"/api/events/{original['id']}",
        json={"event_datetime": "2030-02-01T00:00:00Z"},
        headers=admin,
    )
    assert response.status_code == 200
    assert (
        client.get("/api/bookings/me", headers=customer).json()[0]["event"]["event_datetime"]
        == "2030-02-01T00:00:00Z"
    )
    assert_inventory(database, original["id"], capacity=10, available=10)


def test_historical_confirmed_booking_still_locks_schedule_allows_unchanged_time(event_client):
    client, admin, customer = event_client
    original = create_event(client, admin)
    book(client, customer, original["id"])
    client.app.state.clock = lambda session: NOW + timedelta(days=5)
    allowed = client.put(
        f"/api/events/{original['id']}",
        json={"name": "Historical", "event_datetime": original["event_datetime"]},
        headers=admin,
    )
    assert allowed.status_code == 200
    denied = client.put(
        f"/api/events/{original['id']}",
        json={"event_datetime": "2030-02-01T00:00:00Z"},
        headers=admin,
    )
    assert denied.status_code == 409
    assert denied.json()["error"]["code"] == "SCHEDULE_LOCKED"


@pytest.mark.parametrize("cancel_first", [False, True])
def test_reschedule_rechecks_confirmed_status_after_waiting_for_cancel(
    event_client, database: Engine, cancel_first
):
    client, admin, customer = event_client
    original = create_event(client, admin)
    booking = book(client, customer, original["id"], 2)
    with api_instances(client) as clients:

        def cancel(instance):
            return instance.post(f"/api/bookings/{booking['id']}/cancel", headers=customer)

        def reschedule(instance):
            return instance.put(
                f"/api/events/{original['id']}",
                json={"event_datetime": "2030-02-01T00:00:00Z"},
                headers=admin,
            )

        first, second = (cancel, reschedule) if cancel_first else (reschedule, cancel)
        responses = ordered_requests(
            database, clients, lambda: first(clients[0]), lambda: second(clients[1])
        )
    assert [r.status_code for r in responses] == ([200, 200] if cancel_first else [409, 200])
    assert client.get(f"/api/events/{original['id']}", headers=customer).json()[
        "event_datetime"
    ] == ("2030-02-01T00:00:00Z" if cancel_first else original["event_datetime"])
    rows = assert_inventory(database, original["id"], capacity=10, available=10)
    assert len(rows) == 1 and rows[0]["status"] == "cancelled"


@pytest.mark.parametrize("operation", ["cancel", "add", "price", "delete", "reschedule"])
@pytest.mark.parametrize("admin_first", [False, True])
def test_booking_and_competing_mutation_follow_observed_serial_order(
    event_client, database: Engine, operation, admin_first
):
    client, admin, customer = event_client
    original = create_event(client, admin, available_seats=1, ticket_price="0.10")
    prior = book(client, customer, original["id"]) if operation == "cancel" else None
    with api_instances(client) as clients:

        def competing(instance):
            if operation == "cancel":
                return instance.post(f"/api/bookings/{prior['id']}/cancel", headers=customer)
            if operation == "add":
                return instance.post(
                    f"/api/events/{original['id']}/add-seats", json={"seats": 2}, headers=admin
                )
            if operation == "price":
                return instance.put(
                    f"/api/events/{original['id']}", json={"ticket_price": "0.25"}, headers=admin
                )
            if operation == "delete":
                return instance.delete(f"/api/events/{original['id']}", headers=admin)
            return instance.put(
                f"/api/events/{original['id']}",
                json={"event_datetime": "2030-02-01T00:00:00Z"},
                headers=admin,
            )

        def booking(instance):
            return instance.post(
                f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer
            )

        first, second = (competing, booking) if admin_first else (booking, competing)
        responses = ordered_requests(
            database, clients, lambda: first(clients[0]), lambda: second(clients[1])
        )
        competing_response, booking_response = responses if admin_first else reversed(responses)
    if operation == "delete" and admin_first:
        assert [r.status_code for r in responses] == [204, 404]
        with database.connect() as connection:
            assert connection.scalar(text("SELECT count(*) FROM events")) == 0
            assert connection.scalar(text("SELECT count(*) FROM bookings")) == 0
        return
    expected_book = 409 if operation == "cancel" and not admin_first else 201
    assert booking_response.status_code == expected_book
    if expected_book == 409:
        assert booking_response.json()["error"]["code"] == "INSUFFICIENT_SEATS"
    expected_competing = 409 if operation in ("delete", "reschedule") and not admin_first else 200
    assert competing_response.status_code == expected_competing
    if expected_competing == 409:
        assert competing_response.json()["error"]["code"] == (
            "EVENT_HAS_BOOKINGS" if operation == "delete" else "SCHEDULE_LOCKED"
        )
    capacity = 3 if operation == "add" else 1
    available = 1 if operation == "cancel" and not admin_first else capacity - 1
    rows = assert_inventory(database, original["id"], capacity=capacity, available=available)
    assert len(rows) == (1 if operation != "cancel" or not admin_first else 2)
    confirmed = [row for row in rows if row["status"] == "confirmed"]
    if confirmed:
        assert confirmed[0]["unit_price_snapshot"] == Decimal(
            "0.25" if operation == "price" and admin_first else "0.10"
        )
    if operation == "reschedule":
        event = client.get(f"/api/events/{original['id']}", headers=customer).json()
        assert event["event_datetime"] == (
            "2030-02-01T00:00:00Z" if admin_first else original["event_datetime"]
        )
