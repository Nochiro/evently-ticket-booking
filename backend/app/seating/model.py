from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base


class EventSeat(Base):
    __tablename__ = "event_seats"
    __table_args__ = (
        UniqueConstraint("event_id", "position", name="uq_event_seats_position"),
        UniqueConstraint("event_id", "label", name="uq_event_seats_label"),
        UniqueConstraint("id", "event_id", name="uq_event_seats_identity"),
        CheckConstraint(
            "position > 0 AND row_number > 0 AND seat_number > 0", name="ck_event_seats_position"
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(ForeignKey("events.id", ondelete="RESTRICT"))
    position: Mapped[int]
    row_number: Mapped[int]
    seat_number: Mapped[int]
    label: Mapped[str] = mapped_column(String(12))


class BookingSeat(Base):
    __tablename__ = "booking_seats"
    __table_args__ = (
        ForeignKeyConstraint(
            ["booking_id", "event_id"],
            ["bookings.id", "bookings.event_id"],
            ondelete="RESTRICT",
            name="fk_booking_seats_booking",
        ),
        ForeignKeyConstraint(
            ["seat_id", "event_id"],
            ["event_seats.id", "event_seats.event_id"],
            ondelete="RESTRICT",
            name="fk_booking_seats_event_seat",
        ),
        Index("uq_booking_seats_active", "seat_id", unique=True, postgresql_where=text("active")),
    )
    booking_id: Mapped[UUID] = mapped_column(primary_key=True)
    seat_id: Mapped[UUID] = mapped_column(primary_key=True)
    event_id: Mapped[UUID]
    label: Mapped[str] = mapped_column(String(12))
    position: Mapped[int]
    active: Mapped[bool]
