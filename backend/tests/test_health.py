"""R01/R11/R14 T42/T44/T45: real PostgreSQL readiness and bounded failures."""

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.config import Settings
from app.main import create_app


def test_liveness_does_not_require_database(monkeypatch) -> None:
    url = Settings().database_url.get_secret_value().replace(":5432/", ":1/")
    monkeypatch.setenv("EVENTLY_DATABASE_URL", url)
    with TestClient(create_app()) as client:
        response = client.get("/health/live")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


def test_readiness_tracks_missing_schema_migration_and_recovery(database: Engine) -> None:
    with TestClient(create_app()) as client:
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable"}
        command.upgrade(Config("alembic.ini"), "head")
        command.upgrade(Config("alembic.ini"), "head")
        assert client.get("/health/ready").json() == {"status": "ready"}
        assert client.get("/health/ready").status_code == 200
        with database.begin() as connection:
            connection.execute(text("UPDATE alembic_version SET version_num = 'unknown_revision'"))
        assert client.get("/health/ready").status_code == 503
        with database.begin() as connection:
            connection.execute(
                text("UPDATE alembic_version SET version_num = '0005_reserved_seating'")
            )
        assert client.get("/health/ready").status_code == 200
        assert client.app.state.database.engine.pool.checkedout() == 0


def test_database_connectivity_failure_is_sanitized(monkeypatch) -> None:
    url = Settings().database_url.get_secret_value().replace(":5432/", ":1/")
    monkeypatch.setenv("EVENTLY_DATABASE_URL", url)
    with TestClient(create_app()) as client:
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable"}


def test_configured_cors_origin_only() -> None:
    with TestClient(create_app()) as client:
        allowed = client.get("/health/live", headers={"Origin": "http://localhost:5173"})
        denied = client.get("/health/live", headers={"Origin": "https://untrusted.example"})
        assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
        assert "access-control-allow-origin" not in denied.headers
