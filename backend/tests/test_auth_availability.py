"""R02 T45/A17: known rolled-back outages differ from ambiguous commits."""

from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from auth_helpers import VALID
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text
from sqlalchemy.exc import OperationalError

from app.auth.tokens import issue_token
from app.config import Settings
from app.main import create_app


@pytest.mark.parametrize("path", ["register", "login", "me"])
def test_known_connection_failure_is_sanitized_503(database: Engine, monkeypatch, path):
    command.upgrade(Config("alembic.ini"), "head")
    settings = Settings()
    token = issue_token(uuid4(), settings)
    monkeypatch.setenv(
        "EVENTLY_DATABASE_URL", settings.database_url.get_secret_value().replace(":5432/", ":1/")
    )
    with TestClient(create_app()) as client:
        if path == "me":
            response = client.get("/api/auth/me", headers={"Authorization": "Bearer " + token})
        else:
            body = (
                VALID
                if path == "register"
                else {"email": VALID["email"], "password": VALID["password"]}
            )
            response = client.post("/api/auth/" + path, json=body)
        assert response.status_code == 503
        assert response.json() == {
            "error": {
                "code": "TEMPORARILY_UNAVAILABLE",
                "message": "The service is temporarily unavailable.",
                "fields": [],
            }
        }
        assert client.app.state.database.engine.pool.checkedout() == 0
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM users")) == 0


def test_commit_connection_failure_does_not_claim_retryable_rollback(client, database: Engine):
    def fail_commit(connection):
        raise OperationalError("commit", {}, RuntimeError("private-commit-detail"))

    engine = client.app.state.database.engine
    event.listen(engine, "commit", fail_commit)
    try:
        response = client.post("/api/auth/register", json=VALID)
    finally:
        event.remove(engine, "commit", fail_commit)
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "private-commit-detail" not in response.text
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM users")) == 0
