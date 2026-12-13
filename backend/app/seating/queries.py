from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.seating.model import BookingSeat
from app.seating.schemas import SeatReference


def assigned_seats(
    session: Session, booking_ids: Sequence[UUID]
) -> dict[UUID, list[SeatReference]]:
    """Fetch retained seat identities once for a receipt or an entire history page."""
    result: dict[UUID, list[SeatReference]] = {}
    if not booking_ids:
        return result
    for seat in session.scalars(
        select(BookingSeat)
        .where(BookingSeat.booking_id.in_(booking_ids))
        .order_by(BookingSeat.position)
    ):
        result.setdefault(seat.booking_id, []).append(
            SeatReference(id=seat.seat_id, label=seat.label)
        )
    return result
