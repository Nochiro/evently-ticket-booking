from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.bookings.model import Booking
from app.bookings.schemas import BookingResponse, booking_response
from app.database import Database
from app.errors import temporarily_unavailable
from app.events.model import Event


def my_bookings(database: Database, user_id: UUID) -> list[BookingResponse]:
    try:
        with database.session() as session:
            rows = session.execute(
                select(Booking, Event)
                .join(Event, Event.id == Booking.event_id)
                .where(Booking.user_id == user_id)
                .order_by(Booking.booked_at.desc(), Booking.id)
            )
            return [booking_response(booking, event) for booking, event in rows]
    except OperationalError:
        raise temporarily_unavailable() from None
