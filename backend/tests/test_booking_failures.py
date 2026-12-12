"""R06-R08 T27/T31/T34/T38/T39/T45: real write fault points and lock waits."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event as Signal
from time import monotonic, sleep

import pytest
from booking_helpers import assert_inventory, book
from event_helpers import NOW, create_event
from sqlalchemy import Engine, event, text
from sqlalchemy.exc import OperationalError


def test_failure_before_booking_insert_observes_decrement_and_rolls_back(
    event_client, database: Engine
):
    client, admin, customer = event_client
    original = create_event(client, admin)
    observations = []

    def fail_before_insert(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO bookings"):
            observations.append(connection.scalar(text("SELECT available_seats FROM events")))
            raise OperationalError("insert", {}, RuntimeError("private-diagnostics"))

    engine = client.app.state.database.engine
    event.listen(engine, "before_cursor_execute", fail_before_insert)
    try:
        response = client.post(
            f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer
        )
    finally:
        event.remove(engine, "before_cursor_execute", fail_before_insert)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "TEMPORARILY_UNAVAILABLE"
    assert "private-diagnostics" not in response.text
    assert observations == [9], "The approved algorithm decrements before inserting the booking"
    assert assert_inventory(database, original["id"], capacity=10, available=10) == []
    assert engine.pool.checkedout() == 0


@pytest.mark.parametrize(
    "operation,statement_prefix",
    [
        ("book", "UPDATE events"),
        ("book", "INSERT INTO bookings"),
        ("cancel", "UPDATE bookings"),
        ("cancel", "UPDATE events"),
    ],
)
@pytest.mark.parametrize("temporary", [False, True])
def test_failure_after_a_real_write_rolls_back_every_effect(
    event_client, database: Engine, operation, statement_prefix, temporary
):
    client, admin, customer = event_client
    original = create_event(client, admin)
    existing = book(client, customer, original["id"], 2) if operation == "cancel" else None
    writes = []

    def fail_after_write(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith(statement_prefix):
            writes.append(statement_prefix)
            if temporary:
                raise OperationalError("write", {}, RuntimeError("private-write"))
            raise RuntimeError("private-write")

    engine = client.app.state.database.engine
    event.listen(engine, "after_cursor_execute", fail_after_write)
    try:
        response = (
            client.post(f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer)
            if operation == "book"
            else client.post(f"/api/bookings/{existing['id']}/cancel", headers=customer)
        )
    finally:
        event.remove(engine, "after_cursor_execute", fail_after_write)
    assert writes == [statement_prefix]
    assert response.status_code == (503 if temporary else 500)
    assert response.json()["error"]["code"] == (
        "TEMPORARILY_UNAVAILABLE" if temporary else "INTERNAL_ERROR"
    )
    assert "private-write" not in response.text
    rows = assert_inventory(database, original["id"], capacity=10, available=8 if existing else 10)
    assert len(rows) == (1 if existing else 0)
    if existing:
        assert rows[0]["status"] == "confirmed" and rows[0]["cancelled_at"] is None
    assert engine.pool.checkedout() == 0


@pytest.mark.parametrize("operation", ["book", "cancel"])
def test_commit_failure_is_sanitized_500_without_replaying_mutation(
    event_client, database: Engine, operation
):
    client, admin, customer = event_client
    original = create_event(client, admin)
    existing = book(client, customer, original["id"]) if operation == "cancel" else None
    writes, commits = [], []

    def observe(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith(("INSERT INTO bookings", "UPDATE bookings", "UPDATE events")):
            writes.append(statement.split(" SET")[0].split(" (")[0])

    def fail_commit(connection):
        commits.append(True)
        raise OperationalError("commit", {}, RuntimeError("private-commit"))

    engine = client.app.state.database.engine
    event.listen(engine, "before_cursor_execute", observe)
    event.listen(engine, "commit", fail_commit)
    try:
        response = (
            client.post(f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer)
            if operation == "book"
            else client.post(f"/api/bookings/{existing['id']}/cancel", headers=customer)
        )
    finally:
        event.remove(engine, "before_cursor_execute", observe)
        event.remove(engine, "commit", fail_commit)
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "private-commit" not in response.text
    assert len(commits) == 1 and len(writes) == 2 and len(set(writes)) == 2
    rows = assert_inventory(database, original["id"], capacity=10, available=9 if existing else 10)
    assert len(rows) == (1 if existing else 0)
    if existing:
        assert rows[0]["status"] == "confirmed"
    assert engine.pool.checkedout() == 0


@pytest.mark.parametrize(
    "operation,lock_table", [("book", "events"), ("cancel", "events"), ("cancel", "bookings")]
)
def test_start_time_is_rechecked_after_real_lock_wait(
    event_client, database: Engine, operation, lock_table
):
    client, admin, customer = event_client
    original = create_event(client, admin)
    existing = book(client, customer, original["id"]) if operation == "cancel" else None
    current = [NOW]
    client.app.state.clock = lambda session: current[0]
    attempted, pids = Signal(), []

    def observe(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement and f"FROM {lock_table}" in statement:
            pids.append(connection.connection.driver_connection.info.backend_pid)
            attempted.set()

    engine = client.app.state.database.engine
    event.listen(engine, "before_cursor_execute", observe)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            with database.begin() as holder:
                target_id = original["id"] if lock_table == "events" else existing["id"]
                holder.execute(
                    text(f"SELECT id FROM {lock_table} WHERE id = :id FOR UPDATE"),
                    {"id": target_id},
                )
                future = (
                    pool.submit(
                        client.post,
                        f"/api/events/{original['id']}/book",
                        json={"tickets": 1},
                        headers=customer,
                    )
                    if operation == "book"
                    else pool.submit(
                        client.post, f"/api/bookings/{existing['id']}/cancel", headers=customer
                    )
                )
                assert attempted.wait(timeout=5)
                deadline = monotonic() + 2
                while not holder.scalar(
                    text("SELECT cardinality(pg_blocking_pids(:pid)) > 0"), {"pid": pids[0]}
                ):
                    assert monotonic() < deadline
                    sleep(0.01)
                current[0] = NOW + timedelta(days=3)
            response = future.result(timeout=10)
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EVENT_STARTED"
    rows = assert_inventory(database, original["id"], capacity=10, available=9 if existing else 10)
    assert len(rows) == (1 if existing else 0)
    assert all(row["status"] == "confirmed" for row in rows)


@pytest.mark.parametrize(
    "operation,lock_table", [("book", "events"), ("cancel", "events"), ("cancel", "bookings")]
)
def test_real_lock_timeout_has_known_rollback_semantics(
    event_client, database: Engine, operation, lock_table
):
    client, admin, customer = event_client
    original = create_event(client, admin)
    existing = book(client, customer, original["id"]) if operation == "cancel" else None
    with database.begin() as holder:
        target_id = original["id"] if lock_table == "events" else existing["id"]
        holder.execute(
            text(f"SELECT id FROM {lock_table} WHERE id = :id FOR UPDATE"), {"id": target_id}
        )
        response = (
            client.post(f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer)
            if operation == "book"
            else client.post(f"/api/bookings/{existing['id']}/cancel", headers=customer)
        )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "TEMPORARILY_UNAVAILABLE"
    rows = assert_inventory(database, original["id"], capacity=10, available=9 if existing else 10)
    assert len(rows) == (1 if existing else 0)
    assert all(row["status"] == "confirmed" for row in rows)
    assert client.app.state.database.engine.pool.checkedout() == 0


@pytest.mark.parametrize("operation", ["history", "cancel"])
def test_read_outages_return_sanitized_503(event_client, database: Engine, operation):
    client, admin, customer = event_client
    original = create_event(client, admin)
    existing = book(client, customer, original["id"])

    def fail(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("SELECT") and "FROM bookings" in statement:
            raise OperationalError("read", {}, RuntimeError("private-read"))

    engine = client.app.state.database.engine
    event.listen(engine, "before_cursor_execute", fail)
    try:
        response = (
            client.get("/api/bookings/me", headers=customer)
            if operation == "history"
            else client.post(f"/api/bookings/{existing['id']}/cancel", headers=customer)
        )
    finally:
        event.remove(engine, "before_cursor_execute", fail)
    assert response.status_code == 503
    assert "private-read" not in response.text
    assert_inventory(database, original["id"], capacity=10, available=9)
    assert engine.pool.checkedout() == 0
