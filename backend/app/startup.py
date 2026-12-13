"""Production entrypoint: explicit setup succeeds before the HTTP port is bound."""

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.auth.admin import provision_admin
from app.auth.schemas import RegisterRequest
from app.config import Settings
from app.database import Database
from app.demo import seed_catalogue


class StartupFailure(Exception):
    """Only a safe phase label crosses the process logging boundary."""


def prepare() -> None:
    stage = "configuration"
    database = None
    try:
        settings = Settings()
        if settings.environment != "production":
            raise ValueError("Production entrypoint requires production mode")
        flags = [os.environ.get("EVENTLY_INITIALIZE_" + kind) for kind in ("DEMO", "ADMIN")]
        if any(flag not in (None, "1") for flag in flags):
            raise ValueError("Initialization flags require explicit 1 or removal")
        database = Database(settings)
        target = database.engine.url
        if any(flags) and os.environ.get("EVENTLY_INITIALIZE_DATABASE") != target.database:
            raise ValueError("Initialization requires exact database acknowledgement")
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
                provision_admin(database, admin)
            if flags[0]:
                stage = "demonstration initialization"
                seed_catalogue(database, approved_database=target.database, days_offset=60)
    except Exception:
        raise StartupFailure(stage) from None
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
        stage = str(error) if isinstance(error, StartupFailure) else "configuration"
        print(
            f"Production startup failed during {stage}; server not started. "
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
