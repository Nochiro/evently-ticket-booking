"""R11/T45: consistent HTTP errors never expose exception or validation input."""

from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.main import create_app


def test_unknown_path_has_stable_envelope() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/missing")
        assert response.status_code == 404
        assert response.json() == {
            "error": {"code": "NOT_FOUND", "message": "Resource not found.", "fields": []}
        }


def test_wrong_method_preserves_allow_header() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/health/live")
        assert response.status_code == 405
        assert "GET" in response.headers["allow"]
        assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


class Probe(BaseModel):
    password: int


def test_validation_does_not_echo_input() -> None:
    app = create_app()

    @app.post("/test-validation")
    def validate(probe: Probe) -> dict[str, bool]:
        return {"accepted": True}

    with TestClient(app) as client:
        response = client.post("/test-validation", json={"password": "never-echo-this"})
        assert response.status_code == 422
        assert "never-echo-this" not in response.text
        assert response.json() == {
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Some fields are invalid.",
                "fields": [{"field": "password", "code": "invalid", "message": "Invalid value."}],
            }
        }


def test_unexpected_error_is_sanitized() -> None:
    app = create_app()

    @app.get("/test-failure")
    def fail() -> None:
        raise RuntimeError("private-detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/test-failure")
        assert response.status_code == 500
        assert response.json() == {
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred.",
                "fields": [],
            }
        }
