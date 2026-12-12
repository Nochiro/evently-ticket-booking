from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text

from app.config import Settings
from app.main import create_app


@pytest.fixture
def event_client(client: TestClient, database: Engine):
    from event_helpers import ADMIN_ID, CUSTOMER_ID, NOW, AuthHeaders
    from sqlalchemy import insert

    from app.auth.tokens import issue_token
    from app.users import User

    with database.begin() as connection:
        connection.execute(
            insert(User),
            [
                {
                    "id": ADMIN_ID,
                    "name": "Admin",
                    "email": "admin@example.com",
                    "role": "admin",
                    "password_hash": "unused-test-hash",
                },
                {
                    "id": CUSTOMER_ID,
                    "name": "Customer",
                    "email": "customer@example.com",
                    "role": "customer",
                    "password_hash": "unused-test-hash",
                },
            ],
        )
    client.app.state.clock = lambda session: NOW
    settings = Settings()
    return (
        client,
        AuthHeaders(Authorization="Bearer " + issue_token(ADMIN_ID, settings)),
        AuthHeaders(Authorization="Bearer " + issue_token(CUSTOMER_ID, settings)),
    )


@pytest.fixture
def client(database: Engine) -> Iterator[TestClient]:
    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        yield client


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
