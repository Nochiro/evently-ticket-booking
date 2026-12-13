"""R09/R14/R15 T97: production shell must not hide API or asset failures."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def production_client(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text('<!doctype html><div id="root">Evently shell</div>')
    (tmp_path / "assets" / "index-Ab12Cd34.js").write_text("console.log('Evently')")
    monkeypatch.setenv("EVENTLY_FRONTEND_DIRECTORY", str(tmp_path))
    with TestClient(create_app()) as client:
        yield client


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/login",
        "/register",
        "/events",
        "/events/123",
        "/bookings",
        "/admin",
        "/admin/new",
        "/admin/123/edit",
    ],
)
def test_known_spa_routes_support_direct_navigation(production_client, path):
    response = production_client.get(path)
    assert response.status_code == 200
    assert "Evently shell" in response.text
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_hashed_assets_are_served_with_immutable_cache_and_conditional_reads(production_client):
    response = production_client.get("/assets/index-Ab12Cd34.js")
    assert response.status_code == 200
    assert "console.log" in response.text
    assert response.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert (
        production_client.get(
            "/assets/index-Ab12Cd34.js", headers={"If-None-Match": response.headers["etag"]}
        ).status_code
        == 304
    )


@pytest.mark.parametrize(
    "path",
    [
        "/api/missing",
        "/api",
        "/health/missing",
        "/assets/missing.js",
        "/assets",
        "/missing.js",
        "/events/missing.js",
        "/not-a-client-route",
        "/.env",
        "/assets/../index.html",
    ],
)
def test_missing_resources_never_become_spa_success(production_client, path):
    response = production_client.get(path, follow_redirects=False)
    assert response.status_code == 404
    assert "Evently shell" not in response.text


def test_api_health_and_documentation_remain_accessible(production_client):
    assert production_client.get("/api/events").status_code == 401
    assert production_client.get("/health/live").json() == {"status": "ok"}
    assert production_client.get("/openapi.json").status_code == 200
    assert production_client.get("/docs").status_code == 200
    assert production_client.get("/redoc").status_code == 200
    assert production_client.post("/bookings").status_code in (404, 405)


def test_no_proxy_dependent_slash_redirects(production_client):
    response = production_client.get(
        "/api/events/",
        headers={"X-Forwarded-Proto": "http", "X-Forwarded-Host": "evil.example"},
        follow_redirects=False,
    )
    assert response.status_code == 404
    assert "location" not in response.headers


def test_spa_preserves_unknown_api_and_existing_method_error_contracts(production_client):
    assert production_client.post("/api/unknown", json={}).status_code == 404
    assert production_client.post("/api/auth/me", json={}).status_code == 405
