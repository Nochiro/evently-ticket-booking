from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import SecretStr, model_validator
from pydantic_core import PydanticCustomError
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="EVENTLY_", extra="forbid", hide_input_in_errors=True
    )

    environment: Literal["development", "test", "production"] = "development"
    database_url: SecretStr
    jwt_secret: SecretStr
    jwt_issuer: str = "evently-api"
    jwt_audience: str = "evently-web"
    cors_origins: list[str] = ["http://localhost:5173"]
    frontend_directory: Path | None = None

    @model_validator(mode="after")
    def validate_targets(self) -> Settings:
        key = self.jwt_secret.get_secret_value()
        if len(key.encode("utf-8")) < 32 or len(set(key)) < 8 or "replace-with" in key.lower():
            raise PydanticCustomError(
                "CONFIG_JWT_SECRET",
                "A strong environment signing key of at least 32 bytes is required",
            )
        if not self.jwt_issuer.strip():
            raise PydanticCustomError(
                "CONFIG_JWT_ISSUER", "JWT issuer and audience must be nonblank"
            )
        if not self.jwt_audience.strip():
            raise PydanticCustomError(
                "CONFIG_JWT_AUDIENCE", "JWT issuer and audience must be nonblank"
            )
        if self.environment == "production" and key.startswith(("test-only-", "ci-only-")):
            raise PydanticCustomError(
                "CONFIG_JWT_SECRET", "Production requires its own random signing key"
            )
        try:
            url = make_url(self.database_url.get_secret_value())
        except ArgumentError, ValueError:
            raise PydanticCustomError(
                "CONFIG_DATABASE_URL_FORMAT", "A valid PostgreSQL URL is required"
            ) from None
        if url.drivername != "postgresql+psycopg":
            raise PydanticCustomError(
                "CONFIG_DATABASE_URL_DRIVER",
                "An explicit PostgreSQL/Psycopg host and database are required",
            )
        if not url.host or not url.database:
            raise PydanticCustomError(
                "CONFIG_DATABASE_URL_TARGET",
                "An explicit PostgreSQL/Psycopg host and database are required",
            )
        if url.query:
            raise PydanticCustomError(
                "CONFIG_DATABASE_URL_QUERY", "Connection query overrides are not supported"
            )
        if self.environment == "test" and (
            url.host != "test-db"
            or url.database != "evently_test"
            or url.username != "evently_test"
        ):
            raise PydanticCustomError(
                "CONFIG_DATABASE_URL_TARGET",
                "Test mode requires the isolated evently_test target on test-db",
            )
        for origin in self.cors_origins:
            # Accessing port validates numeric syntax and the TCP port range.
            try:
                parsed = urlsplit(origin)
                _ = parsed.port
            except ValueError:
                raise PydanticCustomError(
                    "CONFIG_CORS_ORIGINS", "CORS origins require a valid URL and port"
                ) from None
            if (
                parsed.scheme not in {"https", "http"}
                or not parsed.hostname
                or "*" in origin
                or any(character.isspace() for character in origin)
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
            ):
                raise PydanticCustomError(
                    "CONFIG_CORS_ORIGINS", "CORS entries must be exact HTTP(S) origins"
                )
            if self.environment == "production" and parsed.scheme != "https":
                raise PydanticCustomError(
                    "CONFIG_CORS_ORIGINS", "Production CORS origins require HTTPS"
                )
        return self
