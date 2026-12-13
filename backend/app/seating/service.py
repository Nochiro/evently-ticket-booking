from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.database import Database
from app.errors import ApiError, temporarily_unavailable
from app.events.model import Event
from app.seating.model import BookingSeat, EventSeat
from app.seating.schemas import MAX_RESERVED_SEATS, SeatAvailability


def row_label(number: int) -> str:
    label = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        label = chr(65 + remainder) + label
    return label


def append_seats(session: Session, event: Event, count: int) -> None:
    if event.seating_mode != "reserved":
        return
    if event.total_capacity + count > MAX_RESERVED_SEATS:
        raise ApiError(409, "SEATING_LIMIT", "Reserved seating supports at most 2,000 seats.")
    assert event.seat_columns is not None
    for offset in range(event.total_capacity, event.total_capacity + count):
        row, column = divmod(offset, event.seat_columns)
        session.add(
            EventSeat(
                event_id=event.id,
                position=offset + 1,
                row_number=row + 1,
                seat_number=column + 1,
                label=f"{row_label(row + 1)}{column + 1}",
            )
        )


def available_query(event_id: UUID) -> Select[tuple[EventSeat]]:
    return (
        select(EventSeat)
        .where(
            EventSeat.event_id == event_id,
            ~select(BookingSeat.seat_id)
            .where(BookingSeat.seat_id == EventSeat.id, BookingSeat.active)
            .exists(),
        )
        .order_by(EventSeat.position)
    )


def choose_seats(
    session: Session, event: Event, tickets: int, selection: list[UUID] | None
) -> list[EventSeat]:
    if event.seating_mode != "reserved":
        if selection is not None:
            raise ApiError(
                422,
                "INVALID_SEATS",
                "General admission uses a ticket quantity, without seat identifiers.",
            )
        return []
    if selection is None:
        return list(session.scalars(available_query(event.id).limit(tickets)))
    chosen = list(
        session.scalars(
            select(EventSeat)
            .where(EventSeat.event_id == event.id, EventSeat.id.in_(selection))
            .order_by(EventSeat.position)
        )
    )
    if len(chosen) != tickets:
        raise ApiError(422, "INVALID_SEATS", "Every selected seat must belong to this event.")
    available = set(
        session.scalars(
            available_query(event.id)
            .with_only_columns(EventSeat.id)
            .where(EventSeat.id.in_(selection))
        )
    )
    taken = [seat.label for seat in chosen if seat.id not in available]
    if taken:
        raise ApiError(
            409,
            "SEATS_UNAVAILABLE",
            f"Seats {', '.join(taken)} are no longer available. Choose alternatives.",
        )
    return chosen


def seat_map(database: Database, event_id: UUID) -> list[SeatAvailability]:
    try:
        with database.session() as session:
            if session.get(Event, event_id) is None:
                raise ApiError(404, "NOT_FOUND", "Event not found.")
            active = (
                select(BookingSeat.seat_id)
                .where(BookingSeat.seat_id == EventSeat.id, BookingSeat.active)
                .exists()
            )
            rows = session.execute(
                select(EventSeat, active)
                .where(EventSeat.event_id == event_id)
                .order_by(EventSeat.position)
            )
            return [
                SeatAvailability(
                    id=seat.id,
                    label=seat.label,
                    row_number=seat.row_number,
                    seat_number=seat.seat_number,
                    available=not booked,
                )
                for seat, booked in rows
            ]
    except OperationalError:
        raise temporarily_unavailable() from None
