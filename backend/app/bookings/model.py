from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        UniqueConstraint("id", "event_id", name="uq_bookings_event_identity"),
        CheckConstraint("tickets > 0", name="ck_bookings_tickets"),
        CheckConstraint(
            "unit_price_snapshot BETWEEN 0 AND 99999999.99", name="ck_bookings_unit_price"
        ),
        CheckConstraint(
            "total_price BETWEEN 0 AND 999999999999999999.99 "
            "AND total_price = unit_price_snapshot * tickets",
            name="ck_bookings_total",
        ),
        CheckConstraint(
            "(status = 'confirmed' AND cancelled_at IS NULL) OR "
            "(status = 'cancelled' AND cancelled_at IS NOT NULL AND cancelled_at >= booked_at)",
            name="ck_bookings_status",
        ),
        Index("ix_bookings_user_date", "user_id", "booked_at"),
        Index("ix_bookings_event_status", "event_id", "status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    event_id: Mapped[UUID] = mapped_column(ForeignKey("events.id", ondelete="RESTRICT"))
    tickets: Mapped[int]
    unit_price_snapshot: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    total_price: Mapped[Decimal] = mapped_column(Numeric(20, 2))
    booked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(9))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
