"""ADR-002/T45: decision time advances inside a real PostgreSQL transaction."""

from datetime import timedelta

from sqlalchemy import Engine, text

from app.clock import database_now
from app.config import Settings
from app.database import Database


def test_production_clock_is_aware_and_not_frozen_at_transaction_start(database: Engine):
    store = Database(Settings())
    try:
        with store.session() as session, session.begin():
            started = session.scalar(text("SELECT transaction_timestamp()"))
            first = database_now(session)
            session.execute(text("SELECT pg_sleep(0.01)"))
            second = database_now(session)
            assert first.utcoffset() == second.utcoffset() == timedelta(0)
            assert second > first >= started
            assert session.scalar(text("SELECT transaction_timestamp()")) == started
    finally:
        store.close()
