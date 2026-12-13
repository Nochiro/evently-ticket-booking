"""H03/R02-R04/R08 T91-T94: real PostgreSQL browser sessions and Bearer compatibility."""

from datetime import UTC, datetime

import jwt
import pytest
from auth_helpers import VALID
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import Settings

ORIGIN = {"Origin": "http://localhost:5173"}
COOKIE = "evently_session"


def start(client):
    assert client.post("/api/auth/register", json=VALID).status_code == 201
    response = client.post("/api/auth/session", headers=ORIGIN, json=VALID_LOGIN)
    assert response.status_code == 200
    return response


VALID_LOGIN = {"email": VALID["email"], "password": VALID["password"]}


def csrf(response):
    return {**ORIGIN, "X-CSRF-Token": response.json()["csrf_token"]}


def test_browser_login_restores_without_exposing_or_renewing_jwt(client):
    response = start(client)
    assert set(response.json()) == {"user", "expires_at", "csrf_token"}
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie
    assert "Path=/" in cookie and "Max-Age=1800" in cookie
    assert "Domain=" not in cookie and "Secure" not in cookie
    restored = client.get("/api/auth/session")
    assert restored.status_code == 200
    assert restored.json() == response.json()
    assert restored.headers["cache-control"] == "no-store"
    assert response.headers["cache-control"] == "no-store"
    assert "set-cookie" not in restored.headers
    assert client.get("/api/events").status_code == 200


@pytest.mark.parametrize(
    "origin", [None, "null", "https://evil.example", "http://localhost:5173.evil"]
)
def test_browser_login_rejects_untrusted_or_missing_origin(client, origin):
    headers = {} if origin is None else {"Origin": origin}
    response = client.post("/api/auth/session", headers=headers, json=VALID_LOGIN)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_REJECTED"
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize("headers", [{}, ORIGIN, {**ORIGIN, "X-CSRF-Token": "wrong"}])
def test_cookie_mutations_require_session_bound_csrf(client, database, headers):
    start(client)
    response = client.post("/api/events", headers=headers, json={})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_REJECTED"
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 0


def test_valid_csrf_does_not_grant_admin_and_role_is_current(client, database):
    response = start(client)
    assert client.post("/api/events", headers=csrf(response), json={}).status_code == 403
    with database.begin() as connection:
        connection.execute(text("UPDATE users SET role='admin'"))
    assert client.get("/api/auth/session").json()["user"]["role"] == "admin"
    assert client.post("/api/events", headers=csrf(response), json={}).status_code == 422
    with database.begin() as connection:
        connection.execute(text("UPDATE users SET role='customer'"))
    assert client.get("/api/events?scope=all").status_code == 403


def test_logout_deletes_cookie_and_cannot_be_cross_site(client):
    response = start(client)
    assert client.delete("/api/auth/session", headers=ORIGIN).status_code == 403
    assert client.get("/api/auth/session").status_code == 200
    logged_out = client.delete("/api/auth/session", headers=csrf(response))
    assert logged_out.status_code == 204
    assert "Max-Age=0" in logged_out.headers["set-cookie"]
    assert COOKIE not in client.cookies
    assert client.get("/api/auth/session").status_code == 401
    assert client.get("/api/bookings/me").status_code == 401


def test_expiry_rejects_restoration_and_mutation_but_allows_cookie_deletion(client):
    start(client)
    settings = Settings()
    claims = jwt.decode(client.cookies[COOKIE], options={"verify_signature": False})
    claims["iat"] = int(datetime.now(UTC).timestamp()) - 1900
    claims["exp"] = claims["iat"] + 1800
    expired = jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")
    client.cookies.clear()
    client.cookies.set(COOKIE, expired)
    assert client.get("/api/auth/session").status_code == 401
    assert client.post("/api/events", headers=ORIGIN, json={}).status_code == 401


def test_independent_contexts_cannot_use_another_sessions_csrf(client):
    response = start(client)
    with TestClient(client.app, raise_server_exceptions=False) as other:
        assert other.get("/api/auth/session").status_code == 401
        other_data = {**VALID, "email": "other@example.com"}
        assert other.post("/api/auth/register", json=other_data).status_code == 201
        own = other.post("/api/auth/session", headers=ORIGIN, json=other_data | {})
        # Login accepts only credentials, so the registration name must be rejected.
        assert own.status_code == 422
        own = other.post(
            "/api/auth/session",
            headers=ORIGIN,
            json={"email": other_data["email"], "password": VALID["password"]},
        )
        assert own.status_code == 200
        assert other.delete("/api/auth/session", headers=csrf(response)).status_code == 403
        assert other.get("/api/auth/session").json()["user"]["email"] == "other@example.com"
        assert client.delete("/api/auth/session", headers=csrf(response)).status_code == 204
        assert other.get("/api/auth/session").status_code == 200


@pytest.mark.parametrize("authorization", ["Basic invalid", "Bearer invalid", "Bearer", ""])
def test_bad_authorization_cannot_fall_back_to_valid_cookie(client, authorization):
    start(client)
    assert client.get("/api/events", headers={"Authorization": authorization}).status_code == 401


def test_original_bearer_login_and_mutations_need_no_cookie_or_csrf(client):
    start(client)
    response = client.post("/api/auth/login", json=VALID_LOGIN)
    assert set(response.json()) == {"access_token", "token_type", "expires_in", "user"}
    assert "set-cookie" not in response.headers
    client.cookies.clear()
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.post("/api/events", headers=headers, json={}).status_code == 403


def test_credentialed_cors_allows_only_trusted_origin_and_csrf_header(client):
    response = client.options(
        "/api/events",
        headers={
            **ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "X-CSRF-Token,Content-Type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-credentials"] == "true"
    assert response.headers["access-control-allow-origin"] == ORIGIN["Origin"]
    rejected = client.options(
        "/api/events",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in rejected.headers


def test_production_cookie_is_host_prefixed_secure_and_deleted_with_same_scope(client):
    assert client.post("/api/auth/register", json=VALID).status_code == 201
    settings = Settings(
        environment="production",
        cors_origins=["https://events.example.com"],
        jwt_secret="production-test-fixture-random-material-9A6b3C8d7E2f",
    )
    client.app.state.settings = settings
    response = client.post(
        "/api/auth/session", json=VALID_LOGIN, headers={"Origin": "https://events.example.com"}
    )
    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert cookie.startswith("__Host-evently_session=")
    assert all(flag in cookie for flag in ["Secure", "HttpOnly", "Path=/", "SameSite=lax"])
    assert "Domain=" not in cookie
    # HTTP clients must not send Secure cookies; copy only into an HTTPS request.
    from app.auth.browser import csrf_value

    token = client.cookies["__Host-evently_session"]
    result = client.delete(
        "https://testserver/api/auth/session",
        headers={
            "Origin": "https://events.example.com",
            "X-CSRF-Token": csrf_value(token, settings),
        },
    )
    assert result.status_code == 204
    assert "__Host-evently_session=" in result.headers["set-cookie"]
    assert "Secure" in result.headers["set-cookie"] and "Max-Age=0" in result.headers["set-cookie"]


def test_cookie_booking_ownership_and_exact_restoration_keep_bearer_compatibility(
    event_client, database
):
    from event_helpers import create_event

    client, admin, other_customer = event_client
    response = start(client)
    event = create_event(client, admin)
    path = f"/api/events/{event['id']}/book"
    assert client.post(path, headers=ORIGIN, json={"tickets": 2}).status_code == 403
    booking = client.post(path, headers=csrf(response), json={"tickets": 2})
    assert booking.status_code == 201
    assert booking.json()["total_price"] == "251.00"
    cancel = f"/api/bookings/{booking.json()['id']}/cancel"
    assert client.post(cancel, headers=other_customer).status_code == 404
    assert client.post(cancel, headers=admin).status_code == 404
    assert client.post(cancel, headers=csrf(response)).status_code == 200
    assert client.post(cancel, headers=csrf(response)).status_code == 409
    with database.connect() as connection:
        assert connection.scalar(text("SELECT available_seats FROM events")) == 10
        assert connection.scalar(text("SELECT count(*) FROM bookings")) == 1
        assert connection.scalar(text("SELECT status FROM bookings")) == "cancelled"


def test_logout_retry_after_lost_acknowledgement_confirms_already_empty_browser(client):
    response = start(client)
    # The browser applied deletion but the application may have lost its response.
    assert client.delete("/api/auth/session", headers=csrf(response)).status_code == 204
    assert COOKIE not in client.cookies
    retry = client.delete("/api/auth/session", headers=csrf(response))
    assert retry.status_code == 204
    assert "Max-Age=0" in retry.headers["set-cookie"]
    assert client.get("/api/auth/session").status_code == 401
    assert (
        client.delete("/api/auth/session", headers={"Origin": "https://evil.example"}).status_code
        == 403
    )
