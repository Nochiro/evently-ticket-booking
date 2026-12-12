"""R02/R11: T01-T03, T40/T42 real PostgreSQL registration contract."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from app.main import create_app

VALID = {"name": "  Ada  ", "email": " Ada@Example.com ", "password": " passphrase "}


@pytest.fixture
def client(database: Engine):
    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        yield client


def test_register_customer_commits_safe_response(client, database: Engine):
    response = client.post("/api/auth/register", json=VALID)
    assert response.status_code == 201
    user = response.json()
    assert set(user) == {"id", "name", "email", "role", "created_at"}
    UUID(user["id"])
    assert user["name"] == "Ada"
    assert user["email"] == "ada@example.com"
    assert user["role"] == "customer"
    assert user["created_at"].endswith("Z")
    with database.connect() as connection:
        row = connection.execute(text("SELECT * FROM users")).mappings().one()
        assert str(row["id"]) == user["id"]
        assert row["password_hash"].startswith("$argon2id$")
        assert VALID["password"] not in row["password_hash"]


def test_duplicate_normalized_email_conflicts(client, database: Engine):
    assert client.post("/api/auth/register", json=VALID).status_code == 201
    response = client.post("/api/auth/register", json={**VALID, "email": "ada@example.COM"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_EXISTS"
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM users")) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"name": " "},
        {"name": "x" * 101},
        {"name": True},
        {"name": None},
        {"email": "invalid"},
        {"email": "x" * 250 + "@example.com"},
        {"email": 123},
        {"password": "x" * 7},
        {"password": "x" * 129},
        {"password": None},
        {"password": 12345678},
        {"role": "admin"},
        {"id": "chosen"},
        {"password_hash": "chosen"},
        {"created_at": "chosen"},
    ],
)
def test_invalid_registration_never_writes(client, database: Engine, change):
    response = client.post("/api/auth/register", json={**VALID, **change})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert VALID["password"] not in response.text
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM users")) == 0


@pytest.mark.parametrize("body", [{}, {"name": "Ada"}, None, [], "invalid"])
def test_missing_or_malformed_registration(client, body):
    assert (
        client.post(
            "/api/auth/register", json=body, headers={"Content-Type": "application/json"}
        ).status_code
        == 422
    )


@pytest.mark.parametrize("password", ["x" * 8, "界" * 128, " " * 8])
def test_approved_password_boundaries(client, password):
    assert (
        client.post("/api/auth/register", json={**VALID, "password": password}).status_code == 201
    )


def test_concurrent_duplicate_registration_one_committed_winner(client, database: Engine):
    barrier = Barrier(2, timeout=10)
    pids = []
    # Synchronize actual INSERTs on separate checked-out DB connections.
    from sqlalchemy import event

    def before_insert(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO users"):
            pids.append(connection.connection.driver_connection.info.backend_pid)
            barrier.wait()

    engine = client.app.state.database.engine
    event.listen(engine, "before_cursor_execute", before_insert)
    try:
        with ThreadPoolExecutor(max_workers=2) as workers:
            futures = [
                workers.submit(client.post, "/api/auth/register", json=VALID) for _ in range(2)
            ]
            responses = [future.result(timeout=20) for future in futures]
    finally:
        event.remove(engine, "before_cursor_execute", before_insert)
    assert sorted(response.status_code for response in responses) == [201, 409]
    assert len(set(pids)) == 2
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM users")) == 1


@pytest.mark.parametrize(
    "column,value",
    [
        ("role", "owner"),
        ("email", "Ada@example.com"),
        ("email", " ada@example.com "),
    ],
)
def test_database_enforces_role_and_normalized_identity(client, database: Engine, column, value):
    assert client.post("/api/auth/register", json=VALID).status_code == 201
    with pytest.raises(IntegrityError), database.begin() as connection:
        connection.execute(text(f"UPDATE users SET {column} = :value"), {"value": value})


def test_database_unique_email_constraint(client, database: Engine):
    assert client.post("/api/auth/register", json=VALID).status_code == 201
    with pytest.raises(IntegrityError), database.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users (id, name, email, password_hash, role, created_at) "
                "SELECT gen_random_uuid(), name, email, password_hash, role, created_at "
                "FROM users"
            )
        )
