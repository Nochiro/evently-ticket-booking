"""R01/R11/R14 T42/T44: verify infrastructure with committed PostgreSQL data."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text

from app.config import Settings
from app.database import Database


def test_empty_database_upgrade_repeat_and_reupgrade(database: Engine) -> None:
    config = Config("alembic.ini")
    assert inspect(database).get_table_names() == []
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    assert set(inspect(database).get_table_names()) == {
        "alembic_version",
        "users",
        "events",
        "bookings",
        "event_seats",
        "booking_seats",
    }
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    with database.connect() as connection:
        assert (
            connection.scalar(text("SELECT version_num FROM alembic_version"))
            == "0005_reserved_seating"
        )


def test_session_rolls_back_failure_and_releases_connection(database: Engine) -> None:
    with database.begin() as connection:
        connection.execute(text("CREATE TABLE foundation_probe (id integer PRIMARY KEY)"))
    store = Database(Settings())
    try:
        with pytest.raises(RuntimeError, match="injected failure"):
            with store.session() as session, session.begin():
                session.execute(text("INSERT INTO foundation_probe VALUES (1)"))
                raise RuntimeError("injected failure")
        assert store.engine.pool.checkedout() == 0
        with database.connect() as connection:
            assert connection.scalar(text("SELECT count(*) FROM foundation_probe")) == 0
    finally:
        store.close()


def test_independent_connections_observe_committed_fixture(database: Engine) -> None:
    with database.begin() as connection:
        connection.execute(text("CREATE TABLE foundation_probe (id integer PRIMARY KEY)"))
        connection.execute(text("INSERT INTO foundation_probe VALUES (7)"))
    barrier = Barrier(2, timeout=5)

    def read_committed() -> tuple[int, int]:
        with database.connect() as connection:
            pid = connection.scalar(text("SELECT pg_backend_pid()"))
            barrier.wait()
            value = connection.scalar(text("SELECT id FROM foundation_probe"))
            return pid, value

    with ThreadPoolExecutor(max_workers=2) as workers:
        first, second = [workers.submit(read_committed) for _ in range(2)]
        first_pid, first_value = first.result(timeout=10)
        second_pid, second_value = second.result(timeout=10)
    assert first_pid != second_pid
    assert first_value == second_value == 7
