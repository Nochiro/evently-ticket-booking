from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_serializer, model_validator
from sqlalchemy import select
from sqlalchemy.orm import object_session

from app.bookings.model import Booking
from app.events.model import Event
from app.events.schemas import MAX_SEATS
from app.seating.model import BookingSeat
from app.seating.schemas import SeatReference


class BookRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tickets: Annotated[int, Field(strict=True, gt=0, le=MAX_SEATS)]
    seat_ids: Annotated[list[UUID], Field(min_length=1, max_length=2000)] | None = None

    @model_validator(mode="after")
    def valid_selection(self) -> BookRequest:
        if "seat_ids" in self.model_fields_set and (
            self.seat_ids is None
            or len(self.seat_ids) != self.tickets
            or len(set(self.seat_ids)) != len(self.seat_ids)
        ):
            raise ValueError("Select unique seats matching the ticket quantity")
        return self


class HistoryQuery(BaseModel):
    """My Bookings accepts no client-controlled selectors or filters."""

    model_config = ConfigDict(extra="forbid")


class EventSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    event_code: str
    name: str
    venue: str
    category: str
    event_datetime: datetime


class BookingResponse(BaseModel):
    id: UUID
    user_id: UUID
    event_id: UUID
    event: EventSummary
    tickets: int
    unit_price_snapshot: Decimal
    total_price: Decimal
    currency: Literal["INR"] = "INR"
    booked_at: datetime
    status: Literal["confirmed", "cancelled"]
    cancelled_at: datetime | None
    seats: list[SeatReference] = Field(default_factory=list)

    @field_serializer("unit_price_snapshot", "total_price")
    def serialize_money(self, value: Decimal) -> str:
        return format(value, ".2f")


def booking_response(booking: Booking, event: Event) -> BookingResponse:
    session = object_session(booking)
    assigned = (
        list(
            session.scalars(
                select(BookingSeat)
                .where(BookingSeat.booking_id == booking.id)
                .order_by(BookingSeat.position)
            )
        )
        if session is not None
        else []
    )
    return BookingResponse(
        id=booking.id,
        user_id=booking.user_id,
        event_id=booking.event_id,
        event=EventSummary.model_validate(event),
        tickets=booking.tickets,
        unit_price_snapshot=booking.unit_price_snapshot,
        total_price=booking.total_price,
        booked_at=booking.booked_at,
        status=booking.status,
        cancelled_at=booking.cancelled_at,
        seats=[SeatReference(id=seat.seat_id, label=seat.label) for seat in assigned],
    )
