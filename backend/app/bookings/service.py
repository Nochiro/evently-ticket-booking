from uuid import UUID

from app.bookings.model import Booking
from app.bookings.schemas import BookingResponse, booking_response
from app.clock import Clock
from app.database import Database
from app.errors import ApiError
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
