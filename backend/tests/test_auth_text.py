"""Phase 6 security audit, R02/R11 T03/T61: invalid text fails at the boundary."""

import json

import pytest
from auth_helpers import VALID
from sqlalchemy import text


@pytest.mark.parametrize(
    "field,value", [("name", "A\x00da"), ("name", "A\ud800da"), ("password", "long-pass\ud800word")]
)
def test_registration_rejects_non_database_or_invalid_unicode_text(client, database, field, value):
    response = client.post(
        "/api/auth/register",
        content=json.dumps({**VALID, field: value}),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM users")) == 0


def test_login_rejects_invalid_unicode_before_password_verification(client):
    response = client.post(
        "/api/auth/login",
        content=json.dumps(
            {
                "email": VALID["email"],
                "password": "long-pass\ud800word",
            }
        ),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
