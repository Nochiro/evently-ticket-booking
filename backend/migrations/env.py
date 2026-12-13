from alembic import context
from sqlalchemy import create_engine, pool

from app.bookings.model import Booking
from app.config import Settings
from app.events.model import Event
from app.models import Base
from app.seating.model import BookingSeat, EventSeat
from app.users import User

target_metadata = Base.metadata
assert User.metadata is Event.metadata is Booking.metadata is target_metadata
assert BookingSeat.metadata is EventSeat.metadata is target_metadata


def run_migrations() -> None:
    url = Settings().database_url.get_secret_value()
    if context.is_offline_mode():
        context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_engine(url, poolclass=pool.NullPool, connect_args={"connect_timeout": 5})
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
