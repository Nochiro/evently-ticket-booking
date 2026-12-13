from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from app.auth.dependencies import current_user
from app.auth.schemas import UserResponse
from app.bookings.queries import my_bookings
from app.bookings.schemas import BookingResponse, BookRequest, HistoryQuery
from app.bookings.service import book_event, cancel_booking
from app.errors import ErrorResponse
from app.events.json_route import ExactJSONRoute
from app.http import require_json

router = APIRouter(
    prefix="/api",
    tags=["Bookings"],
    route_class=ExactJSONRoute,
    responses={status: {"model": ErrorResponse} for status in (401, 404, 409, 415, 422, 500, 503)},
)


@router.post(
    "/events/{id}/book",
    status_code=201,
    response_model=BookingResponse,
    dependencies=[Depends(require_json)],
)
def book(
    id: UUID,
    data: BookRequest,
    request: Request,
    user: Annotated[UserResponse, Depends(current_user)],
) -> BookingResponse:
    return book_event(
        request.app.state.database,
        request.app.state.clock,
        id,
        user.id,
        data.tickets,
        data.seat_ids,
    )


@router.get("/bookings/me", response_model=list[BookingResponse])
def history(
    request: Request,
    user: Annotated[UserResponse, Depends(current_user)],
    query: Annotated[HistoryQuery, Query()],
) -> list[BookingResponse]:
    return my_bookings(request.app.state.database, user.id)


@router.post("/bookings/{id}/cancel", response_model=BookingResponse)
def cancel(
    id: UUID, request: Request, user: Annotated[UserResponse, Depends(current_user)]
) -> BookingResponse:
    return cancel_booking(request.app.state.database, request.app.state.clock, id, user.id)
