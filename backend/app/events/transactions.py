from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.database import Database
from app.errors import ApiError, temporarily_unavailable
from app.events.model import Event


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


@contextmanager
def locked_event(database: Database, event_id: UUID) -> Iterator[tuple[Session, Event]]:
    """Every event/inventory writer enters through the same event-first transaction."""
    with event_transaction(database) as session:
        event = session.scalar(select(Event).where(Event.id == event_id).with_for_update())
        if event is None:
            raise ApiError(404, "NOT_FOUND", "Event not found.")
        yield session, event
