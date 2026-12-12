from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from decimal import Decimal
from threading import Barrier
from threading import Event as Signal
from time import monotonic, sleep

from event_helpers import NOW
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text

from app.main import create_app


def book(client, headers, event_id: str, tickets: int = 1):
    response = client.post(
        f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()


def assert_inventory(database: Engine, event_id: str, *, capacity: int, available: int):
    # Always observe committed final state through an independent connection.
    with database.connect() as connection:
        actual = connection.execute(
            text(
                "SELECT total_capacity, available_seats, "
                "COALESCE((SELECT SUM(tickets) FROM bookings "
                "WHERE event_id = events.id AND status = 'confirmed'), 0) "
                "FROM events WHERE id = :id"
            ),
            {"id": event_id},
        ).one()
        assert tuple(actual) == (capacity, available, capacity - available)
        assert 0 <= actual.available_seats <= actual.total_capacity
        rows = (
            connection.execute(
                text("SELECT * FROM bookings WHERE event_id = :id"), {"id": event_id}
            )
            .mappings()
            .all()
        )
        for row in rows:
            assert row["total_price"] == row["unit_price_snapshot"] * row["tickets"]
            assert row["unit_price_snapshot"] >= Decimal(0)
            assert row["tickets"] > 0
            assert (row["status"] == "cancelled") == (row["cancelled_at"] is not None)
        assert (
            connection.scalar(
                text(
                    "SELECT count(*) FROM bookings b LEFT JOIN events e ON e.id = b.event_id "
                    "LEFT JOIN users u ON u.id = b.user_id WHERE e.id IS NULL OR u.id IS NULL"
                )
            )
            == 0
        )
        return rows


@contextmanager
def api_instances(client: TestClient) -> Iterator[tuple[TestClient, TestClient]]:
    with TestClient(create_app(), raise_server_exceptions=False) as other:
        other.app.state.clock = lambda session: NOW
        yield client, other


def race_requests(clients: tuple[TestClient, ...], calls: list[Callable]):
    barrier = Barrier(len(calls), timeout=10)
    pids = []

    def synchronize(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement and "FROM events" in statement:
            pids.append(connection.connection.driver_connection.info.backend_pid)
            barrier.wait()

    engines = {client.app.state.database.engine for client in clients}
    for engine in engines:
        event.listen(engine, "before_cursor_execute", synchronize)
    try:
        with ThreadPoolExecutor(max_workers=len(calls)) as pool:
            futures = [pool.submit(call) for call in calls]
            responses = [future.result(timeout=20) for future in futures]
    finally:
        for engine in engines:
            event.remove(engine, "before_cursor_execute", synchronize)
    assert len(set(pids)) == len(calls), "Race must use independent physical connections"
    return responses


def ordered_requests(
    database: Engine, clients: tuple[TestClient, TestClient], first: Callable, second: Callable
):
    """Hold the first request's actual event lock until the second is blocked in PG."""
    locked, attempted, release = Signal(), Signal(), Signal()
    first_pids, second_pids = [], []

    def hold_first(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement and "FROM events" in statement:
            first_pids.append(connection.connection.driver_connection.info.backend_pid)
            locked.set()
            assert release.wait(timeout=10)

    def observe_second(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement and "FROM events" in statement:
            second_pids.append(connection.connection.driver_connection.info.backend_pid)
            attempted.set()

    first_engine, second_engine = [client.app.state.database.engine for client in clients]
    event.listen(first_engine, "after_cursor_execute", hold_first)
    event.listen(second_engine, "before_cursor_execute", observe_second)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            one = pool.submit(first)
            try:
                assert locked.wait(timeout=5), "First request did not acquire event lock"
                two = pool.submit(second)
                assert attempted.wait(timeout=5), "Second request did not attempt event lock"
                with database.connect() as observer:
                    deadline = monotonic() + 2
                    while not observer.scalar(
                        text("SELECT :holder = ANY(pg_blocking_pids(:waiter))"),
                        {"holder": first_pids[0], "waiter": second_pids[0]},
                    ):
                        assert monotonic() < deadline, (
                            "PostgreSQL never observed the competing wait"
                        )
                        sleep(0.01)
            finally:
                release.set()
            responses = [one.result(timeout=10), two.result(timeout=10)]
    finally:
        event.remove(first_engine, "after_cursor_execute", hold_first)
        event.remove(second_engine, "before_cursor_execute", observe_second)
    assert first_pids[0] != second_pids[0]
    return responses
