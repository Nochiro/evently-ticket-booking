"""R04/R05 T09/T16/T19/T21-T23: metadata-only PUT and atomic seat changes."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from event_helpers import create_event
from sqlalchemy import Engine, event, text


def test_partial_update_preserves_omitted_fields_and_inventory(event_client):
    client, admin, _ = event_client
    original = create_event(client, admin, description="Original description")
    response = client.put(
        "/api/events/" + original["id"],
        json={"name": " New name ", "ticket_price": "0.10"},
        headers=admin,
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "New name" and updated["ticket_price"] == "0.10"
    for field in original.keys() - {"name", "ticket_price", "updated_at"}:
        assert updated[field] == original[field]
    assert client.get("/api/events/" + original["id"], headers=admin).json() == updated
    response = client.put(
        "/api/events/" + original["id"],
        json={
            "venue": " New Hall ",
            "category": " Theatre ",
            "event_datetime": "2030-01-04T12:30:00+05:30",
        },
        headers=admin,
    )
    assert response.status_code == 200
    scheduled = response.json()
    assert (scheduled["venue"], scheduled["category"], scheduled["event_datetime"]) == (
        "New Hall",
        "Theatre",
        "2030-01-04T07:00:00Z",
    )
    assert scheduled["name"] == updated["name"]
    assert scheduled["ticket_price"] == updated["ticket_price"]
    assert scheduled["available_seats"] == scheduled["total_capacity"] == 10


def test_clear_description_and_keep_own_normalized_code(event_client):
    client, admin, _ = event_client
    original = create_event(client, admin, description="Clear me")
    response = client.put(
        "/api/events/" + original["id"],
        json={"description": None, "event_code": " evening-1 "},
        headers=admin,
    )
    assert response.status_code == 200
    assert response.json()["description"] is None
    assert response.json()["event_code"] == "EVENING-1"


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"name": None},
        {"venue": None},
        {"category": None},
        {"event_code": None},
        {"event_datetime": None},
        {"ticket_price": None},
        {"name": " "},
        {"name": "x" * 161},
        {"ticket_price": "1.001"},
        {"ticket_price": True},
        {"event_datetime": "2030-01-02T00:00:00"},
        {"available_seats": 0},
        {"total_capacity": 0},
        {"id": "chosen"},
        {"created_at": "chosen"},
        {"updated_at": "chosen"},
        {"currency": "USD"},
    ],
)
def test_invalid_or_protected_updates_leave_full_row_unchanged(event_client, body):
    client, admin, _ = event_client
    original = create_event(client, admin)
    path = "/api/events/" + original["id"]
    assert client.put(path, json=body, headers=admin).status_code == 422
    assert client.get(path, headers=admin).json() == original


def test_changed_past_time_is_rejected_but_unchanged_historical_time_is_allowed(
    event_client, database: Engine
):
    client, admin, _ = event_client
    original = create_event(client, admin)
    path = "/api/events/" + original["id"]
    assert (
        client.put(
            path,
            json={"event_datetime": "2030-01-01T00:00:00Z", "name": "Must roll back"},
            headers=admin,
        ).status_code
        == 422
    )
    assert client.get(path, headers=admin).json() == original
    with database.begin() as connection:
        connection.execute(text("UPDATE events SET event_datetime = '2029-01-01T00:00:00Z'"))
    assert client.put(path, json={"name": "Historical metadata"}, headers=admin).status_code == 200
    assert (
        client.put(path, json={"event_datetime": "2029-01-01T00:00:00Z"}, headers=admin).status_code
        == 200
    )
    assert (
        client.put(path, json={"event_datetime": "2029-12-01T00:00:00Z"}, headers=admin).status_code
        == 422
    )


def test_duplicate_update_conflict_rolls_back_other_metadata(event_client):
    client, admin, _ = event_client
    create_event(client, admin, event_code="taken")
    original = create_event(client, admin, event_code="other")
    path = "/api/events/" + original["id"]
    response = client.put(
        path, json={"event_code": " taken ", "name": "Must not persist"}, headers=admin
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EVENT_CODE_EXISTS"
    assert client.get(path, headers=admin).json() == original


def test_delete_unbooked_event_returns_empty_204(event_client, database: Engine):
    client, admin, _ = event_client
    original = create_event(client, admin)
    path = "/api/events/" + original["id"]
    response = client.delete(path, headers=admin)
    assert response.status_code == 204 and response.content == b""
    assert client.get(path, headers=admin).status_code == 404
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 0


@pytest.mark.parametrize(
    "method,suffix,body",
    [("PUT", "", {"name": "Edit"}), ("DELETE", "", None), ("POST", "/add-seats", {"seats": 1})],
)
def test_mutation_auth_and_missing_resource_priority(event_client, method, suffix, body):
    client, admin, customer = event_client
    missing = "/api/events/" + str(uuid4()) + suffix
    assert client.request(method, missing, json=body).status_code == 401
    assert client.request(method, missing, json=body, headers=customer).status_code == 403
    assert (
        client.request(
            method, "/api/events/not-an-id" + suffix, json=body, headers=customer
        ).status_code
        == 403
    )
    assert client.request(method, missing, json=body, headers=admin).status_code == 404
    assert (
        client.request(
            method, "/api/events/not-an-id" + suffix, json=body, headers=admin
        ).status_code
        == 422
    )


@pytest.mark.parametrize("initial,addition", [(0, 1), (0, 2147483647), (10, 50)])
def test_seat_addition_increases_capacity_and_availability_together(
    event_client, initial, addition
):
    client, admin, _ = event_client
    original = create_event(client, admin, available_seats=initial)
    response = client.post(
        "/api/events/" + original["id"] + "/add-seats", json={"seats": addition}, headers=admin
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["available_seats"] == updated["total_capacity"] == initial + addition
    for field in original.keys() - {"available_seats", "total_capacity", "updated_at"}:
        assert updated[field] == original[field]


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"seats": 0},
        {"seats": -1},
        {"seats": 1.5},
        {"seats": 2.0},
        {"seats": True},
        {"seats": "2"},
        {"seats": None},
        {"seats": 2147483648},
        {"seats": 1, "available_seats": 3},
    ],
)
def test_invalid_addition_does_not_change_inventory(event_client, body):
    client, admin, _ = event_client
    original = create_event(client, admin)
    path = "/api/events/" + original["id"]
    assert client.post(path + "/add-seats", json=body, headers=admin).status_code == 422
    assert client.get(path, headers=admin).json() == original


def test_capacity_overflow_is_conflict_without_changes(event_client):
    client, admin, _ = event_client
    original = create_event(client, admin, available_seats=2147483647)
    path = "/api/events/" + original["id"]
    response = client.post(path + "/add-seats", json={"seats": 1}, headers=admin)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CAPACITY_LIMIT"
    assert client.get(path, headers=admin).json() == original


@pytest.mark.parametrize(
    "method,suffix,body",
    [("PUT", "", {"name": "Edit"}), ("DELETE", "", None), ("POST", "/add-seats", {"seats": 1})],
)
def test_commit_failure_restores_full_event_row(event_client, method, suffix, body):
    client, admin, _ = event_client
    original = create_event(client, admin)
    path = "/api/events/" + original["id"]
    engine = client.app.state.database.engine

    def fail_commit(connection):
        raise RuntimeError("private-commit-detail")

    event.listen(engine, "commit", fail_commit)
    try:
        response = client.request(method, path + suffix, json=body, headers=admin)
    finally:
        event.remove(engine, "commit", fail_commit)
    assert response.status_code == 500
    assert "private-commit-detail" not in response.text
    assert client.get(path, headers=admin).json() == original


def test_concurrent_additions_do_not_lose_inventory(event_client, database: Engine):
    client, admin, _ = event_client
    original = create_event(client, admin)
    barrier = Barrier(2, timeout=10)
    pids = []

    def synchronize(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement:
            pids.append(connection.connection.driver_connection.info.backend_pid)
            barrier.wait()

    engine = client.app.state.database.engine
    event.listen(engine, "before_cursor_execute", synchronize)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(
                    client.post,
                    "/api/events/" + original["id"] + "/add-seats",
                    json={"seats": quantity},
                    headers=admin,
                )
                for quantity in [3, 7]
            ]
            assert [future.result(timeout=20).status_code for future in futures] == [200, 200]
    finally:
        event.remove(engine, "before_cursor_execute", synchronize)
    assert len(set(pids)) == 2
    with database.connect() as connection:
        assert tuple(
            connection.execute(text("SELECT total_capacity, available_seats FROM events")).one()
        ) == (20, 20)


def test_concurrent_duplicate_updates_preserve_losing_row(event_client, database: Engine):
    client, admin, _ = event_client
    originals = [create_event(client, admin, event_code=code) for code in ["first", "second"]]
    barrier = Barrier(2, timeout=10)
    pids = []

    def synchronize(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("UPDATE events"):
            pids.append(connection.connection.driver_connection.info.backend_pid)
            barrier.wait()

    engine = client.app.state.database.engine
    event.listen(engine, "before_cursor_execute", synchronize)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(
                    client.put,
                    "/api/events/" + original["id"],
                    json={"event_code": "same", "name": "Winner"},
                    headers=admin,
                )
                for original in originals
            ]
            responses = [future.result(timeout=20) for future in futures]
    finally:
        event.remove(engine, "before_cursor_execute", synchronize)
    assert sorted(response.status_code for response in responses) == [200, 409]
    assert len(set(pids)) == 2
    for original, response in zip(originals, responses, strict=True):
        if response.status_code == 409:
            assert client.get("/api/events/" + original["id"], headers=admin).json() == original
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events WHERE event_code = 'SAME'")) == 1
