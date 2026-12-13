"""Production entrypoint: explicit setup succeeds before the HTTP port is bound."""

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from pydantic_settings import SettingsError
from sqlalchemy import text

from app.auth.admin import provision_admin
from app.auth.schemas import RegisterRequest
from app.config import Settings
from app.database import Database
from app.demo import seed_catalogue

SETTINGS_FIELDS = {
    "environment": "CONFIG_ENVIRONMENT",
    "database_url": "CONFIG_DATABASE_URL",
    "jwt_secret": "CONFIG_JWT_SECRET",
    "jwt_issuer": "CONFIG_JWT_ISSUER",
    "jwt_audience": "CONFIG_JWT_AUDIENCE",
    "cors_origins": "CONFIG_CORS_ORIGINS",
    "frontend_directory": "CONFIG_FRONTEND_DIRECTORY",
}
ADMIN_FIELDS = {
    "name": "CONFIG_ADMIN_NAME",
    "email": "CONFIG_ADMIN_EMAIL",
    "password": "CONFIG_ADMIN_PASSWORD",
}
SAFE_CODES = (
    frozenset(SETTINGS_FIELDS.values())
    | frozenset(ADMIN_FIELDS.values())
    | {
        "CONFIG_PORT",
        "CONFIG_SETTINGS",
        "CONFIG_CORS_ORIGINS_JSON",
        "CONFIG_DATABASE_URL_FORMAT",
        "CONFIG_DATABASE_URL_DRIVER",
        "CONFIG_DATABASE_URL_TARGET",
        "CONFIG_DATABASE_URL_QUERY",
        "CONFIG_DATABASE_SETUP",
        "CONFIG_ADMIN_VALIDATION",
        "CONFIG_INITIALIZE_DEMO",
        "CONFIG_INITIALIZE_ADMIN",
        "CONFIG_INITIALIZE_DATABASE",
        "STARTUP_MIGRATIONS",
        "STARTUP_ADMIN_INITIALIZATION",
        "STARTUP_DEMO_INITIALIZATION",
    }
)


def validation_code(error: ValidationError, fields: dict[str, str]) -> str:
    for detail in error.errors(include_input=False, include_context=False, include_url=False):
        if detail["type"] in SAFE_CODES:
            return detail["type"]
        location = detail["loc"]
        if location and location[0] in fields:
            return fields[location[0]]
    return "CONFIG_SETTINGS"


class StartupFailure(Exception):
    """Only a safe phase label crosses the process logging boundary."""

    def __init__(self, stage: str, code: str) -> None:
        self.stage = (
            stage
            if stage
            in {
                "configuration",
                "migrations",
                "administrator initialization",
                "demonstration initialization",
            }
            else "configuration"
        )
        self.code = code if code in SAFE_CODES else "CONFIG_SETTINGS"
        super().__init__(self.code)


def prepare() -> None:
    stage = "configuration"
    code = "CONFIG_SETTINGS"
    fields = SETTINGS_FIELDS
    database = None
    try:
        try:
            settings = Settings()
        except SettingsError:
            # cors_origins is the only JSON-decoded environment field. Never
            # format the SettingsError, its cause, validation messages or inputs.
            raise StartupFailure(stage, "CONFIG_CORS_ORIGINS_JSON") from None
        if settings.environment != "production":
            raise StartupFailure(stage, "CONFIG_ENVIRONMENT")
        flags = [os.environ.get("EVENTLY_INITIALIZE_" + kind) for kind in ("DEMO", "ADMIN")]
        for flag, kind in zip(flags, ("DEMO", "ADMIN"), strict=True):
            if flag not in (None, "1"):
                raise StartupFailure(stage, "CONFIG_INITIALIZE_" + kind)
        code = "CONFIG_DATABASE_SETUP"
        database = Database(settings)
        target = database.engine.url
        if any(flags) and os.environ.get("EVENTLY_INITIALIZE_DATABASE") != target.database:
            raise StartupFailure(stage, "CONFIG_INITIALIZE_DATABASE")
        fields = ADMIN_FIELDS
        code = "CONFIG_ADMIN_VALIDATION"
        admin = (
            RegisterRequest(
                name=os.environ.get("EVENTLY_ADMIN_NAME"),
                email=os.environ.get("EVENTLY_ADMIN_EMAIL"),
                password=os.environ.get("EVENTLY_ADMIN_PASSWORD"),
            )
            if flags[1]
            else None
        )
        stage = "migrations"
        code = "STARTUP_MIGRATIONS"
        # Serialize startup migration/setup across overlapping deploys. This lock
        # never replaces the event-row locks used by ordinary inventory writers.
        with database.engine.begin() as guard:
            identity = tuple(guard.execute(text("SELECT current_database(), current_user")).one())
            if identity != (target.database, target.username):
                raise ValueError("Unexpected database identity")
            guard.execute(text("SELECT pg_advisory_xact_lock(739134181)"))
            command.upgrade(
                Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head"
            )
            if admin is not None:
                stage = "administrator initialization"
                code = "STARTUP_ADMIN_INITIALIZATION"
                provision_admin(database, admin)
            if flags[0]:
                stage = "demonstration initialization"
                code = "STARTUP_DEMO_INITIALIZATION"
                seed_catalogue(database, approved_database=target.database, days_offset=60)
    except StartupFailure:
        raise
    except ValidationError as error:
        raise StartupFailure(stage, validation_code(error, fields)) from None
    except Exception:
        raise StartupFailure(stage, code) from None
    finally:
        if database is not None:
            database.close()


def main() -> int:
    try:
        port = int(os.environ.get("PORT", "10000"))
        if not 1 <= port <= 65535:
            raise ValueError("Invalid port")
        prepare()
    except (StartupFailure, ValueError) as error:
        stage = error.stage if isinstance(error, StartupFailure) else "configuration"
        code = error.code if isinstance(error, StartupFailure) else "CONFIG_PORT"
        print(
            f"Production startup failed during {stage} [{code}]; server not started. "
            "Check configuration and database state privately.",
            file=sys.stderr,
        )
        return 1
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("EVENTLY_ADMIN_", "EVENTLY_INITIALIZE_"))
    }
    print(
        "Production migration and requested initialization complete; starting server.", flush=True
    )
    os.execvpe(
        "uvicorn",
        [
            "uvicorn",
            "app.main:create_app",
            "--factory",
            "--host",
            "0.0.0.0",
            "--port",
            str(port),
            "--no-proxy-headers",
            "--no-access-log",
            "--limit-concurrency",
            "32",
        ],
        environment,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
