from fastapi import APIRouter, Depends, Request

from app.auth.dependencies import require_admin
from app.auth.routes import require_json
from app.errors import ErrorResponse
from app.events.json_route import ExactJSONRoute
from app.events.schemas import EventCreate, EventResponse
from app.events.service import create_event

router = APIRouter(
    prefix="/api/events",
    tags=["Events"],
    route_class=ExactJSONRoute,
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
