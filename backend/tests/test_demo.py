"""H02 T88/T90: genuine PostgreSQL occupancy, idempotence and customer preservation."""

from datetime import timedelta

import pytest
from booking_helpers import api_instances, assert_inventory, race_requests
from event_helpers import NOW, create_event
from sqlalchemy import text

EXPECTED = {
    "DEMO5B-ORBIT": (40, 24, 5, 8),
    "DEMO5B-CINEMA": (96, 36, 8, 12),
    "DEMO5B-STORIES": (40, 1, 5, 8),
    "DEMO5B-LISTEN": (24, 0, 4, 6),
    "DEMO5B-JAZZ": (120, 35, 10, 12),
    "DEMO5B-WORKSHOP": (30, 1, 0, 0),
    "DEMO5B-FESTIVAL": (500, 320, 0, 0),
}


def seed(client):
    from app.demo import seed_catalogue

    return seed_catalogue(client.app.state.database, client.app.state.clock)


def catalogue(client, customer):
    return {
        item["event_code"]: item
        for item in client.get("/api/events", headers=customer).json()
        if item["event_code"] in EXPECTED
    }


def test_seed_creates_varied_real_occupancy_and_is_idempotent(event_client, database):
    client, _, customer = event_client
    seed(client)
    initial = catalogue(client, customer)
    assert set(initial) == set(EXPECTED)
    for code, (capacity, available, rows, columns) in EXPECTED.items():
        item = initial[code]
        records = assert_inventory(database, item["id"], capacity=capacity, available=available)
        assert sum(row["tickets"] for row in records if row["status"] == "confirmed") == (
            capacity - available
        )
        layout = client.get(f"/api/events/{item['id']}/seats", headers=customer).json()
        assert len(layout) == (capacity if rows else 0)
        if rows:
            assert max(seat["row_number"] for seat in layout) == rows
            assert max(seat["seat_number"] for seat in layout) == columns
            assert sum(seat["available"] for seat in layout) == available
            assert {seat["row_number"] for seat in layout if not seat["available"]} == set(
                range(1, rows + 1)
            )
    with database.connect() as connection:
        before = connection.execute(
            text("SELECT id, status, tickets FROM bookings ORDER BY id")
        ).all()
        assert len(before) == 7
    seed(client)
    assert catalogue(client, customer) == initial
    with database.connect() as connection:
        assert (
            connection.execute(text("SELECT id, status, tickets FROM bookings ORDER BY id")).all()
            == before
        )


def test_seed_preserves_customer_activity_and_unrelated_events(event_client, database):
    client, admin, customer = event_client
    other = create_event(client, admin)
    seed(client)
    flagship = catalogue(client, customer)["DEMO5B-STORIES"]
    path = f"/api/events/{flagship['id']}"
    booked = client.post(path + "/book", json={"tickets": 1}, headers=customer)
    assert booked.status_code == 201
    assert client.put(path, json={"ticket_price": "99.99"}, headers=admin).status_code == 200
    seed(client)
    assert_inventory(database, flagship["id"], capacity=40, available=0)
    assert client.get(path, headers=customer).json()["ticket_price"] == "99.99"
    assert client.get(f"/api/events/{other['id']}", headers=customer).json() == other
    cancel = f"/api/bookings/{booked.json()['id']}/cancel"
    assert client.post(cancel, headers=customer).status_code == 200
    seed(client)
    assert_inventory(database, flagship["id"], capacity=40, available=1)
    assert client.post(cancel, headers=customer).status_code == 409
    assert_inventory(database, flagship["id"], capacity=40, available=1)


def test_seed_never_recreates_cancelled_bookings_or_reschedules(event_client, database):
    client, _, customer = event_client
    seed(client)
    initial = catalogue(client, customer)
    with database.connect() as connection:
        booking_id, user_id = connection.execute(
            text("SELECT id, user_id FROM bookings LIMIT 1")
        ).one()
    from app.bookings.service import cancel_booking

    cancel_booking(client.app.state.database, client.app.state.clock, booking_id, user_id)
    client.app.state.clock = lambda session: NOW + timedelta(days=100)
    seed(client)
    for item in initial.values():
        assert (
            client.get(f"/api/events/{item['id']}", headers=customer).json()["event_datetime"]
            == item["event_datetime"]
        )
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM bookings")) == 7
        assert (
            connection.scalar(text("SELECT count(*) FROM bookings WHERE status='cancelled'")) == 1
        )


@pytest.mark.parametrize("reserved", [True, False])
def test_demo_final_ticket_race_and_normal_recovery(event_client, database, reserved):
    client, admin, customer = event_client
    seed(client)
    item = catalogue(client, customer)["DEMO5B-STORIES" if reserved else "DEMO5B-WORKSHOP"]
    payload = {"tickets": 1}
    if reserved:
        layout = client.get(f"/api/events/{item['id']}/seats", headers=customer).json()
        payload["seat_ids"] = [next(seat["id"] for seat in layout if seat["available"])]
    with api_instances(client) as clients:
        responses = race_requests(
            clients,
            [
                lambda: clients[0].post(
                    f"/api/events/{item['id']}/book", json=payload, headers=customer
                ),
                lambda: clients[1].post(
                    f"/api/events/{item['id']}/book", json=payload, headers=admin
                ),
            ],
        )
    assert sorted(response.status_code for response in responses) == [201, 409]
    winner = next(response.json() for response in responses if response.status_code == 201)
    loser = next(response for response in responses if response.status_code == 409)
    assert loser.json()["error"]["code"] == (
        "SEATS_UNAVAILABLE" if reserved else "INSUFFICIENT_SEATS"
    )
    assert (
        len(assert_inventory(database, item["id"], capacity=item["total_capacity"], available=0))
        == 2
    )
    assert len(winner["seats"]) == (1 if reserved else 0)
    headers = customer if responses[0].status_code == 201 else admin
    cancel = f"/api/bookings/{winner['id']}/cancel"
    assert client.post(cancel, headers=headers).status_code == 200
    assert client.post(cancel, headers=headers).status_code == 409
    assert_inventory(database, item["id"], capacity=item["total_capacity"], available=1)
    if reserved:
        with database.connect() as connection:
            assert (
                connection.scalar(
                    text("SELECT count(*) FROM booking_seats WHERE event_id=:id AND active"),
                    {"id": item["id"]},
                )
                == 39
            )


def test_demo_cli_refuses_production_without_exposing_configuration(monkeypatch, capsys):
    from app.demo import main

    monkeypatch.setenv("EVENTLY_ENVIRONMENT", "production")
    assert main(["--confirm-demo"]) == 1
    assert "postgresql" not in capsys.readouterr().err
