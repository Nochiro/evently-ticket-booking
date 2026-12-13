from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("event_code", name="uq_events_code"),
        CheckConstraint(
            "(seating_mode = 'general_admission' AND seat_columns IS NULL) OR "
            "(seating_mode = 'reserved' AND seat_columns IS NOT NULL "
            "AND seat_columns BETWEEN 1 AND 40 AND total_capacity <= 2000)",
            name="ck_events_seating",
        ),
        CheckConstraint("total_capacity >= 0", name="ck_events_capacity"),
        CheckConstraint(
            "available_seats >= 0 AND available_seats <= total_capacity", name="ck_events_inventory"
        ),
        CheckConstraint("ticket_price BETWEEN 0 AND 99999999.99", name="ck_events_price"),
        CheckConstraint(
            "event_code = upper(btrim(event_code)) AND char_length(event_code) > 0 "
            "AND event_code !~ '[[:cntrl:]]'",
            name="ck_events_code_normalized",
        ),
        CheckConstraint(
            "char_length(btrim(name)) > 0 AND char_length(btrim(venue)) > 0 "
            "AND char_length(btrim(category)) > 0",
            name="ck_events_metadata",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    event_code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    venue: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(60))
    description: Mapped[str | None] = mapped_column(String(5000))
    event_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    total_capacity: Mapped[int]
    available_seats: Mapped[int]
    seating_mode: Mapped[str] = mapped_column(String(17), server_default="general_admission")
    seat_columns: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.clock_timestamp()
    )
