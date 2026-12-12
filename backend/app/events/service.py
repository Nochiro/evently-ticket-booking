from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.clock import Clock
from app.database import Database
from app.errors import ApiError, temporarily_unavailable
from app.events.model import Event
from app.events.schemas import MAX_SEATS, EventCreate, EventResponse, EventUpdate


def create_event(database: Database, clock: Clock, data: EventCreate) -> EventResponse:
    try:
        with database.session() as session, session.begin():
            try:
                if data.event_datetime <= clock(session):
                    raise ApiError(422, "VALIDATION_ERROR", "Event time must be in the future.")
                event = Event(**data.model_dump(), total_capacity=data.available_seats)
                session.add(event)
                session.flush()
                result = EventResponse.model_validate(event)
            except OperationalError:
                raise temporarily_unavailable() from None
    except IntegrityError as exc:
        if exc.orig.diag.constraint_name == "uq_events_code":
            raise ApiError(
                409, "EVENT_CODE_EXISTS", "An event with this code already exists."
            ) from None
        raise
    return result


@contextmanager
def locked_event(database: Database, event_id: UUID) -> Iterator[tuple[Session, Event]]:
    try:
        with database.session() as session, session.begin():
            try:
                event = session.scalar(select(Event).where(Event.id == event_id).with_for_update())
                if event is None:
                    raise ApiError(404, "NOT_FOUND", "Event not found.")
                yield session, event
            except OperationalError:
                raise temporarily_unavailable() from None
    except IntegrityError as exc:
        if exc.orig.diag.constraint_name == "uq_events_code":
            raise ApiError(
                409, "EVENT_CODE_EXISTS", "An event with this code already exists."
            ) from None
        raise


def update_event(
    database: Database, clock: Clock, event_id: UUID, data: EventUpdate
) -> EventResponse:
    with locked_event(database, event_id) as (session, event):
        changes = data.model_dump(exclude_unset=True)
        if data.event_datetime is not None and data.event_datetime != event.event_datetime:
            if data.event_datetime <= clock(session):
                raise ApiError(422, "VALIDATION_ERROR", "Changed event time must be in the future.")
        # Booking-dependent rescheduling checks are added with the booking model in Phase 4.
        for field, value in changes.items():
            setattr(event, field, value)
        session.flush()
        result = EventResponse.model_validate(event)
    return result


def add_seats(database: Database, event_id: UUID, seats: int) -> EventResponse:
    with locked_event(database, event_id) as (session, event):
        if event.total_capacity > MAX_SEATS - seats:
            raise ApiError(
                409, "CAPACITY_LIMIT", "The resulting capacity exceeds the supported limit."
            )
        event.total_capacity += seats
        event.available_seats += seats
        session.flush()
        result = EventResponse.model_validate(event)
    return result


def delete_event(database: Database, event_id: UUID) -> None:
    with locked_event(database, event_id) as (session, event):
        # Phase 4 adds booking-history checks and restrictive foreign keys here.
        session.delete(event)
        session.flush()
