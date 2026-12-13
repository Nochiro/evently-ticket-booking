from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response

from app.auth.dependencies import current_user, require_admin
from app.auth.schemas import UserResponse
from app.errors import ErrorResponse
from app.events.catalogue import event_detail, list_events
from app.events.filters import CatalogueQuery, SearchFilters, unique_query_parameters
from app.events.json_route import ExactJSONRoute
from app.events.schemas import AddSeats, EventCreate, EventResponse, EventUpdate
from app.events.service import add_seats, create_event, delete_event, update_event
from app.http import require_json
from app.seating.schemas import SeatAvailability
from app.seating.service import seat_map

router = APIRouter(
    prefix="/api/events",
    tags=["Events"],
    route_class=ExactJSONRoute,
    dependencies=[Depends(current_user)],
    responses={status: {"model": ErrorResponse} for status in (401, 403, 409, 415, 422, 500, 503)},
)


@router.post(
    "",
    status_code=201,
    response_model=EventResponse,
    dependencies=[Depends(require_admin), Depends(require_json)],
)
def create(data: EventCreate, request: Request) -> EventResponse:
    return create_event(request.app.state.database, request.app.state.clock, data)


@router.get("", response_model=list[EventResponse], dependencies=[Depends(unique_query_parameters)])
def catalogue(
    request: Request,
    query: Annotated[CatalogueQuery, Query()],
    user: Annotated[UserResponse, Depends(current_user)],
) -> list[EventResponse]:
    if query.scope == "all":
        require_admin(user)
    return list_events(
        request.app.state.database, request.app.state.clock, SearchFilters(), query.scope == "all"
    )


@router.get(
    "/search", response_model=list[EventResponse], dependencies=[Depends(unique_query_parameters)]
)
def search(request: Request, filters: Annotated[SearchFilters, Query()]) -> list[EventResponse]:
    return list_events(request.app.state.database, request.app.state.clock, filters)


@router.get("/{id}", response_model=EventResponse, responses={404: {"model": ErrorResponse}})
def detail(id: UUID, request: Request) -> EventResponse:
    return event_detail(request.app.state.database, id)


@router.get("/{id}/seats", response_model=list[SeatAvailability])
def seating(id: UUID, request: Request) -> list[SeatAvailability]:
    return seat_map(request.app.state.database, id)


@router.put(
    "/{id}",
    response_model=EventResponse,
    dependencies=[Depends(require_admin), Depends(require_json)],
    responses={404: {"model": ErrorResponse}},
)
def update(id: UUID, data: EventUpdate, request: Request) -> EventResponse:
    return update_event(request.app.state.database, request.app.state.clock, id, data)


@router.delete(
    "/{id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
    responses={404: {"model": ErrorResponse}},
)
def delete(id: UUID, request: Request) -> Response:
    delete_event(request.app.state.database, id)
    return Response(status_code=204)


@router.post(
    "/{id}/add-seats",
    response_model=EventResponse,
    dependencies=[Depends(require_admin), Depends(require_json)],
    responses={404: {"model": ErrorResponse}},
)
def increase_seats(id: UUID, data: AddSeats, request: Request) -> EventResponse:
    return add_seats(request.app.state.database, id, data.seats)
