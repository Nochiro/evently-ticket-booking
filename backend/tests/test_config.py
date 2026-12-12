"""R01/R11/R14, T44/T45/T61: refuse unsafe configuration before connecting."""

from secrets import token_urlsafe

import pytest
from pydantic import ValidationError

from app.config import Settings

DEV_URL = "postgresql+psycopg://evently_dev:private@db:5432/evently_dev"
TEST_URL = "postgresql+psycopg://evently_test:private@test-db:5432/evently_test"


def test_postgres_configuration_hides_credentials() -> None:
    settings = Settings(environment="development", database_url=DEV_URL)
    assert settings.database_url.get_secret_value() == DEV_URL
    assert "private" not in repr(settings)


@pytest.mark.parametrize(
    "url",
    [
        "sqlite:///local.db",
        "postgresql://user:pass@db/app",
        "not-a-url",
        "postgresql+psycopg://user:pass@/app",
        "postgresql+psycopg://user:pass@db/",
    ],
)
def test_only_explicit_psycopg_postgres_targets_are_accepted(url: str) -> None:
    with pytest.raises(ValidationError):
        Settings(environment="development", database_url=url)


@pytest.mark.parametrize(
    "url",
    [
        DEV_URL,
        TEST_URL.replace("test-db", "db"),
        TEST_URL.replace("evently_test:private", "evently_dev:private"),
        TEST_URL.replace("/evently_test", "/evently_dev"),
    ],
)
def test_test_mode_refuses_development_or_unrecognized_target(url: str) -> None:
    with pytest.raises(ValidationError):
        Settings(environment="test", database_url=url)


def test_explicit_test_target_is_accepted() -> None:
    settings = Settings(environment="test", database_url=TEST_URL)
    assert settings.environment == "test"


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "https://*.example.com",
        "https://user:pass@example.com",
        "https://example.com/path",
        "https://example.com?query=yes",
        "null",
    ],
)
def test_cors_requires_exact_origins(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(environment="development", database_url=DEV_URL, cors_origins=[origin])


def test_production_requires_https_origins() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="production", database_url=DEV_URL, cors_origins=["http://localhost:5173"]
        )


def test_production_accepts_explicit_https_origin() -> None:
    settings = Settings(
        environment="production",
        database_url=DEV_URL,
        cors_origins=["https://events.example.com"],
        jwt_secret=token_urlsafe(48),
    )
    assert settings.cors_origins == ["https://events.example.com"]


@pytest.mark.parametrize("query", ["?host=db", "?dbname=evently_dev", "?options=-c%20role=other"])
def test_connection_query_cannot_override_verified_target(query: str) -> None:
    with pytest.raises(ValidationError):
        Settings(environment="test", database_url=TEST_URL + query)


@pytest.mark.parametrize(
    "origin", ["https://example.com:invalid", "https://example.com:70000", "https://example.com "]
)
def test_invalid_origin_port_and_whitespace_are_rejected(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(environment="development", database_url=DEV_URL, cors_origins=[origin])


@pytest.mark.parametrize(
    "overrides,secret",
    [
        ({"database_url": DEV_URL + "?host=other"}, "private"),
        ({"cors_origins": ["https://user:never-print-this@example.com"]}, "never-print-this"),
    ],
)
def test_configuration_failures_do_not_print_credentials(overrides: dict, secret: str) -> None:
    with pytest.raises(ValidationError) as error:
        Settings(environment="development", **{"database_url": DEV_URL, **overrides})
    assert secret not in str(error.value)
