"""R06-R08 T35-T39/T41: independent API instances, real commits, event-first locks."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from booking_helpers import api_instances, assert_inventory, book, race_requests
from event_helpers import create_event
from sqlalchemy import Engine, event


def test_simultaneous_last_seat_has_one_committed_winner(event_client, database: Engine):
    client, admin, customer = event_client
    original = create_event(client, admin, available_seats=1)
    with api_instances(client) as clients:
        responses = race_requests(
            clients,
            [
                lambda: clients[0].post(
                    f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer
                ),
                lambda: clients[1].post(
                    f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer
                ),
            ],
        )
    assert sorted(response.status_code for response in responses) == [201, 409]
    assert (
        next(r for r in responses if r.status_code == 409).json()["error"]["code"]
        == "INSUFFICIENT_SEATS"
    )
    assert len(assert_inventory(database, original["id"], capacity=1, available=0)) == 1


def test_one_hundred_requests_for_ten_seats(event_client, database: Engine):
    client, admin, customer = event_client
    original = create_event(client, admin)
    start = Barrier(10, timeout=15)
    pids = set()

    def observe(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement:
            pids.add(connection.connection.driver_connection.info.backend_pid)

    with api_instances(client) as clients:
        engines = [instance.app.state.database.engine for instance in clients]
        for engine in engines:
            event.listen(engine, "before_cursor_execute", observe)

        def request(index):
            start.wait()
            return clients[index % 2].post(
                f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer
            )

        try:
            with ThreadPoolExecutor(max_workers=10) as pool:
                responses = list(pool.map(request, range(100)))
        finally:
            for engine in engines:
                event.remove(engine, "before_cursor_execute", observe)
    assert sum(r.status_code == 201 for r in responses) == 10
    assert sum(r.status_code == 409 for r in responses) == 90
    assert all(
        r.json()["error"]["code"] == "INSUFFICIENT_SEATS" for r in responses if r.status_code == 409
    )
    assert len(pids) >= 2
    assert len(assert_inventory(database, original["id"], capacity=10, available=0)) == 10


def test_concurrent_duplicate_cancel_restores_once(event_client, database: Engine):
    client, admin, customer = event_client
    original = create_event(client, admin)
    booking = book(client, customer, original["id"], 3)
    with api_instances(client) as clients:
        responses = race_requests(
            clients,
            [
                lambda: clients[0].post(f"/api/bookings/{booking['id']}/cancel", headers=customer),
                lambda: clients[1].post(f"/api/bookings/{booking['id']}/cancel", headers=customer),
            ],
        )
    assert sorted(r.status_code for r in responses) == [200, 409]
    assert (
        next(r for r in responses if r.status_code == 409).json()["error"]["code"]
        == "ALREADY_CANCELLED"
    )
    rows = assert_inventory(database, original["id"], capacity=10, available=10)
    assert len(rows) == 1 and rows[0]["status"] == "cancelled"


def test_mixed_booking_cancel_and_seat_addition_conserve_inventory(event_client, database: Engine):
    client, admin, customer = event_client
    original = create_event(client, admin, available_seats=3)
    booking = book(client, customer, original["id"], 2)
    with api_instances(client) as clients:
        responses = race_requests(
            clients,
            [
                lambda: clients[0].post(
                    f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer
                ),
                lambda: clients[1].post(f"/api/bookings/{booking['id']}/cancel", headers=customer),
                lambda: clients[0].post(
                    f"/api/events/{original['id']}/add-seats", json={"seats": 5}, headers=admin
                ),
            ],
        )
    assert [r.status_code for r in responses] == [201, 200, 200]
    rows = assert_inventory(database, original["id"], capacity=8, available=7)
    assert len(rows) == 2 and sum(row["status"] == "cancelled" for row in rows) == 1
