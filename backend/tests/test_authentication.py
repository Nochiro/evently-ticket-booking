"""R02/R04 T04-T06/T09: login, strict JWT validation and trusted roles."""

from datetime import UTC, datetime
from uuid import uuid4

import jwt
import pytest
from argon2 import PasswordHasher
from fastapi import Depends
from sqlalchemy import Engine, text
from test_registration import VALID
from test_registration import client as client

from app.config import Settings


def register(client):
    response = client.post("/api/auth/register", json=VALID)
    assert response.status_code == 201
    return response.json()


def login(client, **changes):
    return client.post(
        "/api/auth/login", json={"email": VALID["email"], "password": VALID["password"], **changes}
    )


def test_login_and_current_user_use_safe_contract(client, database: Engine):
    user = register(client)
    response = login(client)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "token_type", "expires_in", "user"}
    assert body["user"] == user
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 1800
    settings = Settings()
    claims = jwt.decode(
        body["access_token"],
        settings.jwt_secret.get_secret_value(),
        algorithms=["HS256"],
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
    )
    assert claims["sub"] == user["id"]
    assert claims["exp"] - claims["iat"] == 1800
    assert "role" not in claims
    assert (
        client.get(
            "/api/auth/me", headers={"Authorization": "Bearer " + body["access_token"]}
        ).json()
        == user
    )
    with database.connect() as connection:
        password_hash = connection.scalar(text("SELECT password_hash FROM users"))
    assert PasswordHasher().verify(password_hash, VALID["password"])


def test_invalid_credentials_are_generic_and_preserve_exact_password(client):
    register(client)
    responses = [
        login(client, password=value) for value in ["incorrect", "x", VALID["password"].strip()]
    ]
    responses.append(login(client, email="unknown@example.com"))
    for response in responses:
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        assert response.json() == {
            "error": {
                "code": "INVALID_CREDENTIALS",
                "message": "Invalid email or password.",
                "fields": [],
            }
        }


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "bad"},
        {"email": None},
        {"password": ""},
        {"password": "x" * 129},
        {"password": 123},
        {"role": "admin"},
        {"other": True},
    ],
)
def test_login_validation_is_safe(client, changes):
    response = login(client, **changes)
    assert response.status_code == 422
    assert VALID["password"] not in response.text


@pytest.mark.parametrize(
    "header", [None, "", "Bearer", "Basic abc", "Bearer garbage", "Bearer a.b.c", "Bearer abc def"]
)
def test_missing_and_malformed_bearer(client, header):
    response = client.get(
        "/api/auth/me", headers={} if header is None else {"Authorization": header}
    )
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


def token_for(user_id, **overrides):
    settings = Settings()
    now = int(datetime.now(UTC).timestamp())
    claims = {
        "sub": user_id,
        "iat": now,
        "exp": now + 1800,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        **overrides,
    }
    return jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")


@pytest.mark.parametrize(
    "changes",
    [
        {"exp": 1},
        {"iat": 9999999999},
        {"iss": "other"},
        {"aud": "other"},
        {"sub": "invalid"},
        {"sub": 123},
        {"sub": str(uuid4())},
        {"sub": None},
        {"exp": "9999999999"},
        {"exp": True},
        {"exp": 9999999999.5},
        {"iat": "1"},
        {"iat": False},
        {"iat": 1.5},
        {"exp": None},
    ],
)
def test_invalid_claims_are_rejected(client, changes):
    user = register(client)
    response = client.get(
        "/api/auth/me", headers={"Authorization": "Bearer " + token_for(user["id"], **changes)}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.parametrize("missing", ["sub", "exp", "iat", "iss", "aud"])
def test_required_claims(client, missing):
    user = register(client)
    settings = Settings()
    claims = jwt.decode(token_for(user["id"]), options={"verify_signature": False})
    del claims[missing]
    token = jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
    )


@pytest.mark.parametrize("kind", ["wrong-key", "wrong-algorithm", "none", "tampered"])
def test_bad_signatures_and_algorithms(client, kind):
    user = register(client)
    settings = Settings()
    token = token_for(user["id"])
    claims = jwt.decode(token, options={"verify_signature": False})
    if kind == "tampered":
        parts = token.split(".")
        parts[2] = ("a" if parts[2][0] != "a" else "b") + parts[2][1:]
        token = ".".join(parts)
    else:
        token = jwt.encode(
            claims,
            ""
            if kind == "none"
            else (
                "wrong-key-with-at-least-thirty-two-bytes"
                if kind == "wrong-key"
                else settings.jwt_secret.get_secret_value()
            ),
            algorithm={"wrong-key": "HS256", "wrong-algorithm": "HS384", "none": "none"}[kind],
        )
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
    )


def test_deleted_user_cannot_use_token_or_login(client, database: Engine):
    register(client)
    token = login(client).json()["access_token"]
    with database.begin() as connection:
        connection.execute(text("DELETE FROM users"))
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
    )
    assert login(client).status_code == 401


def test_authorization_uses_current_database_role_and_closes_lookup_session(
    client, database: Engine
):
    from app.auth.dependencies import require_admin

    @client.app.get("/test-admin", dependencies=[Depends(require_admin)])
    def admin_probe():
        return {"ok": True}

    user = register(client)
    headers = {"Authorization": "Bearer " + token_for(user["id"], role="admin")}
    assert client.get("/test-admin").status_code == 401
    assert client.get("/test-admin", headers=headers).status_code == 403
    with database.begin() as connection:
        connection.execute(text("UPDATE users SET role = 'admin'"))
    assert client.get("/test-admin", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).json()["role"] == "admin"
    with database.begin() as connection:
        connection.execute(text("UPDATE users SET role = 'customer'"))
    assert client.get("/test-admin", headers=headers).status_code == 403
    assert client.app.state.database.engine.pool.checkedout() == 0


@pytest.mark.parametrize("path", ["/api/auth/register", "/api/auth/login"])
def test_auth_rejects_non_json_content_type(client, path):
    response = client.post(
        path,
        content='{"email":"a@example.com","password":"secret-value"}',
        headers={"Content-Type": "text/plain"},
    )
    assert response.status_code == 415
    assert "secret-value" not in response.text


def test_registration_failure_rolls_back_and_never_returns_success(client, database: Engine):
    from sqlalchemy import event

    def fail_commit(connection):
        raise RuntimeError("private-failure")

    engine = client.app.state.database.engine
    event.listen(engine, "commit", fail_commit)
    try:
        response = client.post("/api/auth/register", json=VALID)
    finally:
        event.remove(engine, "commit", fail_commit)
    assert response.status_code == 500
    assert "private-failure" not in response.text
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM users")) == 0


def test_auth_database_failure_is_sanitized(client, database: Engine):
    with database.begin() as connection:
        connection.execute(text("DROP TABLE users"))
    response = login(client)
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "SELECT" not in response.text
