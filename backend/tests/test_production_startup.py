"""R01/R14/R15 T98/T99: real PostgreSQL startup and explicit initialization."""

from datetime import timedelta

import pytest
from sqlalchemy import text


def test_acknowledged_seed_target_keeps_real_occupancy_and_future_review_dates(
    event_client, database, monkeypatch
):
    from app.demo import seed_catalogue

    client, _, customer = event_client
    store = client.app.state.database
    monkeypatch.setattr(store.engine, "url", store.engine.url.set(host="production-internal"))
    with pytest.raises(ValueError, match="Unrecognized"):
        seed_catalogue(store)
    with pytest.raises(ValueError, match="Unrecognized"):
        seed_catalogue(store, approved_database="wrong-database", days_offset=60)
    ids = seed_catalogue(
        store, client.app.state.clock, approved_database="evently_test", days_offset=60
    )
    events = client.get("/api/events", headers=customer).json()
    assert len(ids) == len(events) == 7
    assert all(
        item["event_datetime"] > (client.app.state.clock(None) + timedelta(days=60)).isoformat()
        for item in events
    )
    assert sorted(item["available_seats"] for item in events) == [0, 1, 1, 24, 35, 36, 320]
    flagship = next(item for item in events if item["event_code"] == "DEMO5B-STORIES")
    booked = client.post(
        f"/api/events/{flagship['id']}/book", json={"tickets": 1}, headers=customer
    )
    assert booked.status_code == 201
    assert (
        seed_catalogue(
            store, client.app.state.clock, approved_database="evently_test", days_offset=60
        )
        == ids
    )
    assert (
        client.get(f"/api/events/{flagship['id']}", headers=customer).json()["available_seats"] == 0
    )
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM bookings")) == 8


@pytest.fixture
def production_target(database, monkeypatch):
    monkeypatch.setenv("EVENTLY_ENVIRONMENT", "production")
    monkeypatch.setenv("EVENTLY_JWT_SECRET", "fixture-only-unique-material-9F7a3B8c2D6e1A4d")
    monkeypatch.setenv("EVENTLY_CORS_ORIGINS", '["https://events.example.com"]')
    for key in ("DEMO", "ADMIN", "DATABASE"):
        monkeypatch.delenv("EVENTLY_INITIALIZE_" + key, raising=False)
    return database


def test_startup_migrates_empty_database_and_repeat_preserves_rows(production_target):
    from app.startup import prepare

    prepare()
    with production_target.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users (id,name,email,password_hash,role) VALUES "
                "('12345678-1234-4234-8234-123456789abc','Retained',"
                "'retained@example.com','fixture','customer')"
            )
        )
    prepare()
    with production_target.connect() as connection:
        assert (
            connection.scalar(text("SELECT version_num FROM alembic_version"))
            == "0005_reserved_seating"
        )
        assert connection.scalar(text("SELECT count(*) FROM users")) == 1
        assert connection.scalar(text("SELECT count(*) FROM events")) == 0


@pytest.mark.parametrize(
    "flag,value,target",
    [("DEMO", "1", None), ("ADMIN", "1", "wrong"), ("DEMO", "true", "evently_test")],
)
def test_initialization_acknowledgement_is_validated_before_migration(
    production_target, monkeypatch, flag, value, target
):
    from app.startup import main

    monkeypatch.setenv("EVENTLY_INITIALIZE_" + flag, value)
    if target:
        monkeypatch.setenv("EVENTLY_INITIALIZE_DATABASE", target)
    assert main() == 1
    with production_target.connect() as connection:
        assert (
            connection.scalar(
                text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'")
            )
            == 0
        )


def test_explicit_initialization_is_idempotent_without_admin_password_reset(
    production_target, monkeypatch
):
    from app.auth.passwords import verify_password
    from app.startup import prepare

    for key, value in {
        "EVENTLY_INITIALIZE_DEMO": "1",
        "EVENTLY_INITIALIZE_ADMIN": "1",
        "EVENTLY_INITIALIZE_DATABASE": "evently_test",
        "EVENTLY_ADMIN_NAME": "Private administrator",
        "EVENTLY_ADMIN_EMAIL": "private-admin@example.com",
        "EVENTLY_ADMIN_PASSWORD": "Initial-fixture-password-92",
    }.items():
        monkeypatch.setenv(key, value)
    prepare()
    monkeypatch.setenv("EVENTLY_ADMIN_PASSWORD", "Changed-fixture-password-84")
    prepare()
    with production_target.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 7
        assert connection.scalar(text("SELECT count(*) FROM bookings")) == 7
        role, password_hash = connection.execute(
            text("SELECT role,password_hash FROM users WHERE email='private-admin@example.com'")
        ).one()
        assert role == "admin"
        assert verify_password(password_hash, "Initial-fixture-password-92")
        assert not verify_password(password_hash, "Changed-fixture-password-84")


def test_migration_failure_stops_startup_without_echoing_configuration(production_target, capsys):
    from app.startup import main, prepare

    prepare()
    with production_target.begin() as connection:
        connection.execute(
            text("UPDATE alembic_version SET version_num='invalid-fixture-revision'")
        )
    assert main() == 1
    output = capsys.readouterr()
    assert "migrations" in output.err
    assert "postgresql" not in output.err and "fixture" not in output.err


def test_server_uses_port_ignores_proxy_headers_and_drops_initial_secrets(monkeypatch):
    from app import startup

    monkeypatch.setenv("PORT", "12345")
    monkeypatch.setenv("EVENTLY_ADMIN_PASSWORD", "fixture-not-for-server")
    monkeypatch.setenv("EVENTLY_INITIALIZE_DEMO", "1")
    called = []
    monkeypatch.setattr(startup, "prepare", lambda: called.append("prepared"))
    monkeypatch.setattr(
        startup.os, "execvpe", lambda command, args, env: called.append((command, args, env))
    )
    assert startup.main() == 0
    assert called[0] == "prepared"
    command, args, env = called[1]
    assert command == "uvicorn"
    assert args[args.index("--port") + 1] == "12345"
    assert args[args.index("--host") + 1] == "0.0.0.0"
    assert "--no-proxy-headers" in args and "--no-access-log" in args
    assert "EVENTLY_ADMIN_PASSWORD" not in env
    assert "EVENTLY_INITIALIZE_DEMO" not in env
