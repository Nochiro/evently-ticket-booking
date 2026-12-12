"""R02/T05: signing material fails closed and stays private."""

import pytest
from pydantic import ValidationError

from app.config import Settings


@pytest.mark.parametrize("secret", ["", "short", "replace-with-a-random-signing-secret", "x" * 32])
def test_unsafe_signing_material_is_rejected(secret):
    with pytest.raises(ValidationError) as failure:
        Settings(jwt_secret=secret)
    if secret:
        assert secret not in str(failure.value)


def test_signing_key_is_required(monkeypatch):
    monkeypatch.delenv("EVENTLY_JWT_SECRET")
    with pytest.raises(ValidationError):
        Settings()


def test_signing_key_is_hidden():
    settings = Settings()
    assert settings.jwt_secret.get_secret_value() not in repr(settings)


@pytest.mark.parametrize(
    "key",
    [
        "test-only-signing-key-never-use-in-production-0123456789",
        "ci-only-signing-key-never-use-in-production-0123456789",
    ],
)
def test_production_rejects_compose_test_key(key):
    with pytest.raises(ValidationError):
        Settings(
            environment="production", cors_origins=["https://events.example.com"], jwt_secret=key
        )
