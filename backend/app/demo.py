"""Opt-in fictional catalogue. No resets, counter writes or startup side effects."""

import argparse
import secrets
import sys
from datetime import timedelta
from uuid import NAMESPACE_URL, UUID, uuid5
from zoneinfo import ZoneInfo

from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from app.auth.passwords import hash_password
from app.bookings.model import Booking
from app.bookings.service import book_event
from app.clock import Clock, database_now
from app.config import Settings
from app.database import Database
from app.demo_catalogue import CATALOGUE
from app.errors import ApiError
from app.events.model import Event
from app.events.schemas import EventCreate
from app.events.service import create_event
from app.seating.model import EventSeat
from app.users import User

DEMO_USER = uuid5(NAMESPACE_URL, "evently/fictional-demo-catalogue/v1")
DEMO_EMAIL = "fictional-audience-5b@example.com"


def _demo_user(database: Database) -> UUID:
    with database.session() as session, session.begin():
        user = session.scalar(select(User).where(User.email == DEMO_EMAIL))
        if user is None:
            # No known login credential or privileged role is provisioned for the audience.
            user = User(
                id=DEMO_USER,
                name="Fictional demonstration audience",
                email=DEMO_EMAIL,
                role="customer",
                password_hash=hash_password(secrets.token_urlsafe(48)),
            )
            session.add(user)
        elif user.id != DEMO_USER or user.role != "customer":
            raise ValueError("Demonstration identity is already in use")
    return DEMO_USER


def seed_catalogue(
    database: Database,
    clock: Clock = database_now,
    *,
    approved_database: str | None = None,
    days_offset: int = 0,
) -> list[UUID]:
    target = database.engine.url
    expected = {("db", "evently_dev", "evently_dev"), ("test-db", "evently_test", "evently_test")}
    if (
        approved_database is None
        and (target.host, target.database, target.username) not in expected
    ) or (approved_database is not None and approved_database != target.database):
        raise ValueError("Unrecognized demonstration database")
    # Serializes this opt-in seed only. Inventory still uses the normal event row locks.
    # The guard owns no user/event writes; service calls use separate committed transactions.
    with database.engine.begin() as guard:
        if tuple(guard.execute(text("SELECT current_database(), current_user")).one()) != (
            target.database,
            target.username,
        ):
            raise ValueError("Unrecognized demonstration database identity")
        guard.execute(text("SELECT pg_advisory_xact_lock(739134180)"))
        user_id = _demo_user(database)
        result = []
        for definition in CATALOGUE:
            code = "DEMO5B-" + definition.code
            with database.session() as session:
                existing = session.scalar(select(Event).where(Event.event_code == code))
                if (
                    existing is None
                    and session.scalar(
                        select(Booking.id)
                        .join(Event, Event.id == Booking.event_id)
                        .where(
                            Booking.user_id == user_id,
                            Event.event_code.not_in(["DEMO5B-" + item.code for item in CATALOGUE]),
                        )
                        .limit(1)
                    )
                    is not None
                ):
                    raise ValueError("Demonstration event codes were changed; review existing data")
                now = clock(session)
            if existing is None:
                local = now.astimezone(ZoneInfo("Asia/Kolkata")) + timedelta(
                    days=definition.days + days_offset
                )
                data = EventCreate.model_validate(
                    {
                        "event_code": code,
                        "name": definition.name,
                        "venue": definition.venue,
                        "category": definition.category,
                        "ticket_price": definition.price,
                        "description": definition.description + " Fictional Evently demo v1.",
                        "event_datetime": local.replace(
                            hour=19, minute=0, second=0, microsecond=0
                        ).isoformat(),
                        "available_seats": definition.capacity,
                        **(
                            {
                                "seating_mode": "reserved",
                                "seating_layout": {
                                    "rows": definition.rows,
                                    "columns": definition.columns,
                                },
                            }
                            if definition.rows
                            else {}
                        ),
                    }
                )
                event_id = create_event(database, clock, data).id
            else:
                event_id = existing.id
            result.append(event_id)
            with database.session() as session:
                # ANY retained seed booking is the completion marker, even if later cancelled.
                if (
                    session.scalar(
                        select(Booking.id)
                        .where(Booking.event_id == event_id, Booking.user_id == user_id)
                        .limit(1)
                    )
                    is not None
                ):
                    continue
                event = session.get(Event, event_id)
                if event is None or (
                    event.name,
                    event.venue,
                    event.total_capacity,
                    event.seat_columns,
                ) != (
                    definition.name,
                    definition.venue,
                    definition.capacity,
                    definition.columns or None,
                ):
                    raise ValueError("Demonstration event code is already in use")
                seats = list(
                    session.scalars(
                        select(EventSeat)
                        .where(EventSeat.event_id == event_id)
                        .order_by(EventSeat.position)
                    )
                )
                # 37 is coprime to every reserved capacity; repeatable scattered occupancy.
                offset = sum(code.encode()) % definition.capacity
                selected = (
                    [
                        seats[(i * 37 + offset) % definition.capacity].id
                        for i in range(definition.booked)
                    ]
                    if seats
                    else None
                )
            book_event(database, clock, event_id, user_id, definition.booked, selected)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirm-demo",
        action="store_true",
        required=True,
        help="Explicitly opt in to the isolated development demo dataset",
    )
    parser.parse_args(argv)
    database = None
    try:
        settings = Settings()
        if settings.environment != "development":
            raise ValueError("Demonstration setup requires development mode")
        database = Database(settings)
        ids = seed_catalogue(database)
    except ValueError, SQLAlchemyError, ApiError:
        print(
            "Demo setup refused or incomplete. Check the isolated target and existing data; "
            "no reset was performed. Rerun only after checking the cause.",
            file=sys.stderr,
        )
        return 1
    finally:
        if database is not None:
            database.close()
    print(f"Fictional catalogue ready: {len(ids)} events. Existing activity preserved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
