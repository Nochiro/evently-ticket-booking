from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.bookings.model import Booking
from app.bookings.schemas import BookingResponse, booking_response
from app.clock import Clock
from app.database import Database
from app.errors import ApiError, temporarily_unavailable
from app.events.service import locked_event


def book_event(
    database: Database, clock: Clock, event_id: UUID, user_id: UUID, tickets: int
) -> BookingResponse:
    with locked_event(database, event_id) as (session, event):
        decision_time = clock(session)
        if event.event_datetime <= decision_time:
            raise ApiError(409, "EVENT_STARTED", "This event has started.")
        if tickets > event.available_seats:
            raise ApiError(
                409, "INSUFFICIENT_SEATS", "The requested number of tickets is no longer available."
            )
        event.available_seats -= tickets
        # Flush the inventory write before inserting history, still in this transaction.
        session.flush()
        booking = Booking(
            user_id=user_id,
            event_id=event.id,
            tickets=tickets,
            unit_price_snapshot=event.ticket_price,
            total_price=event.ticket_price * tickets,
            booked_at=decision_time,
            status="confirmed",
        )
        session.add(booking)
        session.flush()
        result = booking_response(booking, event)
    return result


def cancel_booking(
    database: Database, clock: Clock, booking_id: UUID, user_id: UUID
) -> BookingResponse:
    # This unlocked owner-filtered lookup learns only the immutable event ID.
    # Close the read session before beginning the event-first mutation transaction.
    try:
        with database.session() as session:
            event_id = session.scalar(
                select(Booking.event_id).where(Booking.id == booking_id, Booking.user_id == user_id)
            )
    except OperationalError:
        raise temporarily_unavailable() from None
    if event_id is None:
        raise ApiError(404, "NOT_FOUND", "Booking not found.")

    with locked_event(database, event_id) as (session, event):
        booking = session.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())
        if booking is None or booking.user_id != user_id or booking.event_id != event_id:
            raise ApiError(404, "NOT_FOUND", "Booking not found.")
        if booking.status != "confirmed":
            raise ApiError(409, "ALREADY_CANCELLED", "This booking has already been cancelled.")
        decision_time = clock(session)
        if event.event_datetime <= decision_time:
            raise ApiError(409, "EVENT_STARTED", "This event has started.")
        booking.status = "cancelled"
        booking.cancelled_at = decision_time
        event.available_seats += booking.tickets
        session.flush()
        result = booking_response(booking, event)
    return result
