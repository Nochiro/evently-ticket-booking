from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from app.auth.dependencies import current_user, require_admin
from app.auth.routes import require_json
from app.auth.schemas import UserResponse
from app.errors import ErrorResponse
from app.events.catalogue import event_detail, list_events
from app.events.filters import CatalogueQuery, SearchFilters, unique_query_parameters
from app.events.json_route import ExactJSONRoute
from app.events.schemas import EventCreate, EventResponse
from app.events.service import create_event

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
