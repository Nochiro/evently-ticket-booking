from uuid import UUID

from sqlalchemy import delete, select

from app.bookings.model import Booking
from app.clock import Clock
from app.database import Database
from app.errors import ApiError
from app.events.model import Event
from app.events.schemas import MAX_SEATS, EventCreate, EventResponse, EventUpdate
from app.events.transactions import event_transaction, locked_event
from app.seating.model import EventSeat
from app.seating.service import append_seats


def create_event(database: Database, clock: Clock, data: EventCreate) -> EventResponse:
    with event_transaction(database) as session:
        if data.event_datetime <= clock(session):
            raise ApiError(422, "VALIDATION_ERROR", "Event time must be in the future.")
        event = Event(
            **data.model_dump(exclude={"seating_layout", "available_seats"}),
            available_seats=0,
            total_capacity=0,
            seat_columns=data.seating_layout.columns if data.seating_layout else None,
        )
        session.add(event)
        session.flush()
        append_seats(session, event, data.available_seats)
        event.total_capacity = data.available_seats
        event.available_seats = data.available_seats
        session.flush()
        result = EventResponse.model_validate(event)
    return result


def update_event(
    database: Database, clock: Clock, event_id: UUID, data: EventUpdate
) -> EventResponse:
    with locked_event(database, event_id) as (session, event):
        changes = data.model_dump(exclude_unset=True)
        if data.event_datetime is not None and data.event_datetime != event.event_datetime:
            if data.event_datetime <= clock(session):
                raise ApiError(422, "VALIDATION_ERROR", "Changed event time must be in the future.")
            if (
                session.scalar(
                    select(Booking.id)
                    .where(Booking.event_id == event_id, Booking.status == "confirmed")
                    .limit(1)
                )
                is not None
            ):
                raise ApiError(
                    409,
                    "SCHEDULE_LOCKED",
                    "The schedule cannot change while confirmed bookings exist.",
                )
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
        append_seats(session, event, seats)
        event.total_capacity += seats
        event.available_seats += seats
        session.flush()
        result = EventResponse.model_validate(event)
    return result


def delete_event(database: Database, event_id: UUID) -> None:
    with locked_event(database, event_id) as (session, event):
        if (
            session.scalar(select(Booking.id).where(Booking.event_id == event_id).limit(1))
            is not None
        ):
            raise ApiError(
                409, "EVENT_HAS_BOOKINGS", "Events with booking history cannot be deleted."
            )
        session.execute(delete(EventSeat).where(EventSeat.event_id == event_id))
        session.delete(event)
        session.flush()
