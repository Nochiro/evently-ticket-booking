from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, text

from app.config import Settings


@pytest.fixture
def database() -> Iterator[Engine]:
    settings = Settings()
    if settings.environment != "test":
        raise RuntimeError("Database tests require explicit test mode")
    # Settings also verifies exact host, database and user before any connection.
    engine = create_engine(settings.database_url.get_secret_value())
    with engine.connect() as connection:
        identity = connection.execute(text("SELECT current_database(), current_user")).one()
        if tuple(identity) != ("evently_test", "evently_test"):
            raise RuntimeError("Refusing cleanup of an unrecognized PostgreSQL database")

    def reset() -> None:
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))

    try:
        reset()
        yield engine
    finally:
        reset()
        engine.dispose()
