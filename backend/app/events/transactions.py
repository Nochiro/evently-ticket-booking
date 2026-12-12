from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.database import Database
from app.errors import ApiError, temporarily_unavailable


@contextmanager
def event_transaction(database: Database) -> Iterator[Session]:
    try:
        with database.session() as session, session.begin():
            try:
                yield session
            except OperationalError:
                # Exceptions during the use case roll back before returning 503.
                # Commit runs outside this catch: a lost acknowledgement is ambiguous.
                raise temporarily_unavailable() from None
    except IntegrityError as exc:
        if exc.orig.diag.constraint_name == "uq_events_code":
            raise ApiError(
                409, "EVENT_CODE_EXISTS", "An event with this code already exists."
            ) from None
        raise
