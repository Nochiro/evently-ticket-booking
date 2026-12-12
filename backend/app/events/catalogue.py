from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.clock import Clock
from app.database import Database
from app.errors import ApiError, temporarily_unavailable
from app.events.filters import SearchFilters, date_bound
from app.events.model import Event
from app.events.schemas import EventResponse


def literal(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_events(
    database: Database, clock: Clock, filters: SearchFilters, include_past: bool = False
) -> list[EventResponse]:
    try:
        with database.session() as session:
            query = select(Event).order_by(Event.event_datetime, Event.id)
            if not include_past:
                query = query.where(Event.event_datetime > clock(session))
            for column, value in ((Event.name, filters.name), (Event.venue, filters.venue)):
                if value is not None:
                    query = query.where(column.ilike("%" + literal(value) + "%", escape="\\"))
            if filters.category is not None:
                query = query.where(Event.category.ilike(literal(filters.category), escape="\\"))
            if filters.date_from is not None:
                lower, _ = date_bound(filters.date_from, upper=False)
                query = query.where(Event.event_datetime >= lower)
            if filters.date_to is not None:
                upper, exclusive = date_bound(filters.date_to, upper=True)
                query = query.where(
                    Event.event_datetime < upper if exclusive else Event.event_datetime <= upper
                )
            if filters.price_min is not None:
                query = query.where(Event.ticket_price >= filters.price_min)
            if filters.price_max is not None:
                query = query.where(Event.ticket_price <= filters.price_max)
            return [EventResponse.model_validate(event) for event in session.scalars(query)]
    except OperationalError:
        raise temporarily_unavailable() from None


def event_detail(database: Database, event_id: UUID) -> EventResponse:
    try:
        with database.session() as session:
            event = session.get(Event, event_id)
            if event is None:
                raise ApiError(404, "NOT_FOUND", "Event not found.")
            return EventResponse.model_validate(event)
    except OperationalError:
        raise temporarily_unavailable() from None
