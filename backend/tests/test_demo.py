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
    unrelated = client.post(
        f"/api/events/{other['id']}/book", json={"tickets": 2}, headers=customer
    ).json()
    other_after_booking = client.get(f"/api/events/{other['id']}", headers=customer).json()
    seed(client)
    flagship = catalogue(client, customer)["DEMO5B-STORIES"]
    path = f"/api/events/{flagship['id']}"
    booked = client.post(path + "/book", json={"tickets": 1}, headers=customer)
    assert booked.status_code == 201
    assert client.put(path, json={"ticket_price": "99.99"}, headers=admin).status_code == 200
    seed(client)
    assert_inventory(database, flagship["id"], capacity=40, available=0)
    assert client.get(path, headers=customer).json()["ticket_price"] == "99.99"
    current_other = client.get(f"/api/events/{other['id']}", headers=customer).json()
    assert current_other == other_after_booking
    assert_inventory(database, other["id"], capacity=10, available=8)
    history = client.get("/api/bookings/me", headers=customer).json()
    assert next(item for item in history if item["id"] == unrelated["id"]) == unrelated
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


def test_seed_resumes_after_interrupted_setup_without_duplicate_bookings(
    event_client, database, monkeypatch
):
    from app import demo

    client, _, customer = event_client
    original_book = demo.book_event
    calls = 0

    def interrupted(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 3:
            raise RuntimeError("simulated interruption between service transactions")
        return original_book(*args, **kwargs)

    monkeypatch.setattr(demo, "book_event", interrupted)
    with pytest.raises(RuntimeError, match="simulated interruption"):
        seed(client)
    monkeypatch.setattr(demo, "book_event", original_book)
    seed(client)
    assert len(catalogue(client, customer)) == 7
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM bookings")) == 7
    for code, (capacity, available, _, _) in EXPECTED.items():
        assert_inventory(
            database,
            catalogue(client, customer)[code]["id"],
            capacity=capacity,
            available=available,
        )


def test_parallel_seed_commands_create_only_one_initial_booking_per_event(event_client, database):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    client, _, customer = event_client
    barrier = Barrier(2)
    with api_instances(client) as clients:

        def setup(instance):
            barrier.wait(timeout=10)
            return seed(instance)

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(setup, clients))
    assert outcomes[0] == outcomes[1]
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM bookings")) == 7
    for code, (capacity, available, _, _) in EXPECTED.items():
        assert_inventory(
            database,
            catalogue(client, customer)[code]["id"],
            capacity=capacity,
            available=available,
        )


def test_seed_refuses_a_conflicting_fictional_identity(event_client, database):
    from app.demo import DEMO_EMAIL

    client, _, _ = event_client
    with database.begin() as connection:
        connection.execute(
            text("UPDATE users SET email=:email WHERE role='customer'"), {"email": DEMO_EMAIL}
        )
    with pytest.raises(ValueError, match="identity is already in use"):
        seed(client)
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 0


def test_seed_refuses_a_conflicting_event_code_without_modifying_it(event_client, database):
    client, admin, customer = event_client
    original = create_event(client, admin, event_code="DEMO5B-STORIES")
    with pytest.raises(ValueError, match="event code is already in use"):
        seed(client)
    assert client.get(f"/api/events/{original['id']}", headers=customer).json() == original
    assert_inventory(database, original["id"], capacity=10, available=10)


def test_general_admission_keeps_quantity_only_contract_and_seed_preserves_it(
    event_client, database
):
    client, _, customer = event_client
    seed(client)
    item = catalogue(client, customer)["DEMO5B-FESTIVAL"]
    booked = client.post(f"/api/events/{item['id']}/book", json={"tickets": 2}, headers=customer)
    assert booked.status_code == 201
    assert booked.json()["seats"] == []
    assert booked.json()["total_price"] == "1500.00"
    seed(client)
    assert_inventory(database, item["id"], capacity=500, available=318)


def test_unknown_seed_target_is_refused_before_connection_or_writes(
    event_client, database, monkeypatch
):
    client, _, _ = event_client
    engine = client.app.state.database.engine
    monkeypatch.setattr(engine, "url", engine.url.set(host="unknown-db"))
    with pytest.raises(ValueError, match="Unrecognized demonstration database"):
        seed(client)
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 0


def test_changed_seed_code_is_not_mistaken_for_a_missing_event(event_client, database):
    client, admin, customer = event_client
    seed(client)
    item = catalogue(client, customer)["DEMO5B-STORIES"]
    renamed = client.put(
        f"/api/events/{item['id']}", json={"event_code": "OWNER-RENAMED-STORIES"}, headers=admin
    )
    assert renamed.status_code == 200
    with pytest.raises(ValueError, match="codes were changed"):
        seed(client)
    assert client.get(f"/api/events/{item['id']}", headers=customer).json() == renamed.json()
    assert_inventory(database, item["id"], capacity=40, available=1)
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 7
        assert connection.scalar(text("SELECT count(*) FROM bookings")) == 7
