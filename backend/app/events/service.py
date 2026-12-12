from sqlalchemy.exc import IntegrityError, OperationalError

from app.clock import Clock
from app.database import Database
from app.errors import ApiError, temporarily_unavailable
from app.events.model import Event
from app.events.schemas import EventCreate, EventResponse


def create_event(database: Database, clock: Clock, data: EventCreate) -> EventResponse:
    try:
        with database.session() as session, session.begin():
            try:
                if data.event_datetime <= clock(session):
                    raise ApiError(422, "VALIDATION_ERROR", "Event time must be in the future.")
                event = Event(**data.model_dump(), total_capacity=data.available_seats)
                session.add(event)
                session.flush()
                result = EventResponse.model_validate(event)
            except OperationalError:
                raise temporarily_unavailable() from None
    except IntegrityError as exc:
        if exc.orig.diag.constraint_name == "uq_events_code":
            raise ApiError(
                409, "EVENT_CODE_EXISTS", "An event with this code already exists."
            ) from None
        raise
    return result
