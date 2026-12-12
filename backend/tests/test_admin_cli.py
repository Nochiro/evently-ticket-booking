"""R02/R04 T09: explicit environment-backed admin provisioning, no promotion/reset."""

import os
import subprocess
import sys

import pytest
from sqlalchemy import Engine, text
from test_registration import VALID
from test_registration import client as client


def provision(**overrides):
    environment = {
        **os.environ,
        "EVENTLY_ADMIN_NAME": "Administrator",
        "EVENTLY_ADMIN_EMAIL": " Admin@Example.com ",
        "EVENTLY_ADMIN_PASSWORD": "private-cli-passphrase",
        **overrides,
    }
    return subprocess.run(
        [sys.executable, "-m", "app.auth.admin"],
        env=environment,
        capture_output=True,
        text=True,
        timeout=20,
    )


def test_cli_creates_admin_and_repeat_does_not_reset_password(client, database: Engine):
    result = provision()
    assert result.returncode == 0
    assert result.stdout.strip() == "Administrator is ready."
    assert not result.stderr
    with database.connect() as connection:
        row = connection.execute(text("SELECT * FROM users")).mappings().one()
    assert row["role"] == "admin"
    assert row["email"] == "admin@example.com"
    assert row["password_hash"].startswith("$argon2id$")
    result = provision(EVENTLY_ADMIN_PASSWORD="different-password")
    assert result.returncode == 0
    with database.connect() as connection:
        assert connection.scalar(text("SELECT password_hash FROM users")) == row["password_hash"]
    response = client.post(
        "/api/auth/login", json={"email": "admin@example.com", "password": "private-cli-passphrase"}
    )
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"


def test_cli_refuses_to_promote_customer(client, database: Engine):
    assert client.post("/api/auth/register", json=VALID).status_code == 201
    result = provision(EVENTLY_ADMIN_EMAIL=VALID["email"])
    assert result.returncode == 1
    assert "private-cli-passphrase" not in result.stdout + result.stderr
    with database.connect() as connection:
        assert connection.scalar(text("SELECT role FROM users")) == "customer"


@pytest.mark.parametrize(
    "change",
    [
        {"EVENTLY_ADMIN_PASSWORD": ""},
        {"EVENTLY_ADMIN_PASSWORD": "short"},
        {"EVENTLY_ADMIN_PASSWORD": "x" * 129},
        {"EVENTLY_ADMIN_EMAIL": "invalid"},
        {"EVENTLY_ADMIN_NAME": " "},
    ],
)
def test_cli_invalid_input_is_private_and_writes_nothing(client, database: Engine, change):
    result = provision(**change)
    assert result.returncode == 1
    assert (
        result.stderr.strip()
        == "Administrator provisioning failed. Check input, configuration and database."
    )
    assert "private-cli-passphrase" not in result.stdout + result.stderr
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM users")) == 0


def test_cli_database_error_is_sanitized(client):
    result = provision(
        EVENTLY_DATABASE_URL=os.environ["EVENTLY_DATABASE_URL"].replace(":5432/", ":1/")
    )
    assert result.returncode == 1
    assert (
        result.stderr.strip()
        == "Administrator provisioning failed. Check input, configuration and database."
    )
    assert "Traceback" not in result.stderr
