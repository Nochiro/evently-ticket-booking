from uuid import UUID

from sqlalchemy import select

from app.bookings.model import Booking
from app.bookings.queries import owned_booking_event
from app.bookings.schemas import BookingResponse, booking_response
from app.clock import Clock
from app.database import Database
from app.errors import ApiError
from app.events.transactions import locked_event
from app.seating.model import BookingSeat
from app.seating.queries import assigned_seats
from app.seating.service import choose_seats


def book_event(
    database: Database,
    clock: Clock,
    event_id: UUID,
    user_id: UUID,
    tickets: int,
    seat_ids: list[UUID] | None = None,
) -> BookingResponse:
    with locked_event(database, event_id) as (session, event):
        decision_time = clock(session)
        if event.event_datetime <= decision_time:
            raise ApiError(409, "EVENT_STARTED", "This event has started.")
        chosen = choose_seats(session, event, tickets, seat_ids)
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
        for seat in chosen:
            session.add(
                BookingSeat(
                    booking_id=booking.id,
                    event_id=event.id,
                    seat_id=seat.id,
                    label=seat.label,
                    position=seat.position,
                    active=True,
                )
            )
        session.flush()
        result = booking_response(
            booking, event, assigned_seats(session, [booking.id]).get(booking.id, [])
        )
    return result


def cancel_booking(
    database: Database, clock: Clock, booking_id: UUID, user_id: UUID
) -> BookingResponse:
    # The read session closes before beginning the event-first mutation transaction.
    event_id = owned_booking_event(database, booking_id, user_id)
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
        for seat in session.scalars(
            select(BookingSeat).where(BookingSeat.booking_id == booking.id, BookingSeat.active)
        ):
            seat.active = False
        event.available_seats += booking.tickets
        session.flush()
        result = booking_response(
            booking, event, assigned_seats(session, [booking.id]).get(booking.id, [])
        )
    return result
