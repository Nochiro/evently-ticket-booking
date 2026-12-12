from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings


class Database:
    def __init__(self, settings: Settings) -> None:
        self.engine = create_engine(
            settings.database_url.get_secret_value(),
            hide_parameters=True,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            pool_timeout=3,
            connect_args={
                "connect_timeout": 2,
                "options": "-c lock_timeout=3000 -c statement_timeout=5000 -c timezone=UTC",
            },
        )
        self.session_factory = sessionmaker(self.engine, expire_on_commit=False)
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        self.expected_heads = set(ScriptDirectory.from_config(config).get_heads())

    @contextmanager
    def session(self) -> Iterator[Session]:
        # Use-case services own begin/commit. Closing also rolls back unfinished work.
        with self.session_factory() as session:
            yield session

    def is_ready(self) -> bool:
        try:
            with self.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                heads = set(MigrationContext.configure(connection).get_current_heads())
                return bool(self.expected_heads) and heads == self.expected_heads
        except SQLAlchemyError:
            return False

    def close(self) -> None:
        self.engine.dispose()
