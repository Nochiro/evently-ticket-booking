"""R03/R04 T17/T24/T45/T61: lock timing, rollback classification and safe HTTP contracts."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event as Signal
from time import monotonic

import pytest
from event_helpers import EVENT, NOW, create_event
from sqlalchemy import Engine, event, text
from sqlalchemy.exc import OperationalError


def test_rescheduling_checks_time_after_a_real_lock_wait(event_client, database: Engine):
    client, admin, _ = event_client
    original = create_event(client, admin)
    attempted = Signal()
    pids = []
    current = [NOW]
    client.app.state.clock = lambda session: current[0]

    def before_lock(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement:
            pids.append(connection.connection.driver_connection.info.backend_pid)
            attempted.set()

    engine = client.app.state.database.engine
    event.listen(engine, "before_cursor_execute", before_lock)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            with database.begin() as holder:
                holder.execute(
                    text("SELECT id FROM events WHERE id = :id FOR UPDATE"), {"id": original["id"]}
                )
                future = pool.submit(
                    client.put,
                    "/api/events/" + original["id"],
                    json={"event_datetime": "2030-01-01T12:00:00Z"},
                    headers=admin,
                )
                assert attempted.wait(timeout=5)
                deadline = monotonic() + 2
                while not holder.scalar(
                    text("SELECT cardinality(pg_blocking_pids(:pid)) > 0"), {"pid": pids[0]}
                ):
                    assert monotonic() < deadline, "Request did not block on the real event lock"
                    attempted.wait(0.01)
                current[0] = NOW + timedelta(days=3)
            response = future.result(timeout=10)
    finally:
        event.remove(engine, "before_cursor_execute", before_lock)
    assert response.status_code == 422
    assert client.get("/api/events/" + original["id"], headers=admin).json() == original


@pytest.mark.parametrize(
    "method,suffix,body",
    [("PUT", "", {"name": "Edit"}), ("DELETE", "", None), ("POST", "/add-seats", {"seats": 1})],
)
def test_lock_timeout_is_known_rollback_503(event_client, database: Engine, method, suffix, body):
    client, admin, _ = event_client
    original = create_event(client, admin)
    with database.begin() as holder:
        holder.execute(
            text("SELECT id FROM events WHERE id = :id FOR UPDATE"), {"id": original["id"]}
        )
        response = client.request(
            method, "/api/events/" + original["id"] + suffix, json=body, headers=admin
        )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "TEMPORARILY_UNAVAILABLE"
    assert client.get("/api/events/" + original["id"], headers=admin).json() == original
    assert client.app.state.database.engine.pool.checkedout() == 0


def test_commit_operational_failure_is_not_replayed_or_claimed_retryable(event_client):
    client, admin, _ = event_client
    original = create_event(client, admin)
    engine = client.app.state.database.engine
    updates = []

    def count_update(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("UPDATE events"):
            updates.append(statement)

    def ambiguous_commit(connection):
        raise OperationalError("commit", {}, RuntimeError("private-commit"))

    event.listen(engine, "before_cursor_execute", count_update)
    event.listen(engine, "commit", ambiguous_commit)
    try:
        response = client.post(
            "/api/events/" + original["id"] + "/add-seats", json={"seats": 1}, headers=admin
        )
    finally:
        event.remove(engine, "before_cursor_execute", count_update)
        event.remove(engine, "commit", ambiguous_commit)
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert len(updates) == 1
    assert client.get("/api/events/" + original["id"], headers=admin).json() == original


def test_json_quantity_exponent_is_not_an_integer(event_client):
    client, admin, _ = event_client
    original = create_event(client, admin)
    response = client.post(
        "/api/events/" + original["id"] + "/add-seats",
        content='{"seats": 2e0}',
        headers={**admin, "Content-Type": "application/json"},
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        '{"ticket_price":',
        '{"ticket_price": NaN}',
        '{"name": "private-input", "ticket_price": 1e999999999999999999999}',
    ],
)
def test_invalid_json_is_sanitized_422(event_client, body):
    client, admin, _ = event_client
    response = client.post(
        "/api/events", content=body, headers={**admin, "Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "private-input" not in response.text


def test_update_prices_use_exact_numeric_tokens(event_client):
    client, admin, _ = event_client
    original = create_event(client, admin)
    path = "/api/events/" + original["id"]
    for price, expected in [("1.25e1", "12.50"), ("0.10000000000000000001", None)]:
        response = client.put(
            path,
            content='{"ticket_price": ' + price + "}",
            headers={**admin, "Content-Type": "application/json"},
        )
        assert response.status_code == (200 if expected else 422)
        if expected:
            assert response.json()["ticket_price"] == expected
    assert client.get(path, headers=admin).json()["ticket_price"] == "12.50"


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("POST", "/api/events", EVENT),
        ("PUT", "/api/events/not-an-id", {"name": "Update"}),
        ("POST", "/api/events/not-an-id/add-seats", {"seats": 1}),
    ],
)
def test_event_write_content_type_is_json(event_client, method, path, body):
    client, admin, _ = event_client
    response = client.request(
        method, path, content=json.dumps(body), headers={**admin, "Content-Type": "text/plain"}
    )
    assert response.status_code == 415


def test_generated_event_openapi_preserves_paths_fields_and_error_schemas(event_client):
    client, _, _ = event_client
    schema = client.app.openapi()
    expected = {
        "/api/events": ["get", "post"],
        "/api/events/search": ["get"],
        "/api/events/{id}": ["get", "put", "delete"],
        "/api/events/{id}/add-seats": ["post"],
    }
    for path, methods in expected.items():
        for method in methods:
            operation = schema["paths"][path][method]
            assert operation["security"] == [{"HTTPBearer": []}]
            for status in ["401", "403", "422", "500", "503"]:
                assert operation["responses"][status]["content"]["application/json"]["schema"] == {
                    "$ref": "#/components/schemas/ErrorResponse"
                }
    fields = schema["components"]["schemas"]["EventResponse"]["properties"]
    assert "email" not in fields and "password_hash" not in fields
    assert fields["ticket_price"]["type"] == "string"
    assert {
        parameter["name"]
        for parameter in schema["paths"]["/api/events/search"]["get"]["parameters"]
    } == {"name", "venue", "category", "date_from", "date_to", "price_min", "price_max"}
