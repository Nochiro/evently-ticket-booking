from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.auth.dependencies import current_user
from app.auth.schemas import LoginRequest, LoginResponse, RegisterRequest, UserResponse
from app.auth.service import login, register
from app.errors import ApiError, ErrorResponse


def require_json(request: Request) -> None:
    if (
        request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        != "application/json"
    ):
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Use application/json.")


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
    responses={
        500: {"model": ErrorResponse, "description": "Sanitized internal failure"},
        503: {"model": ErrorResponse, "description": "Known rolled-back database outage"},
    },
)

input_errors = {
    415: {"model": ErrorResponse, "description": "JSON content type required"},
    422: {"model": ErrorResponse, "description": "Invalid request fields"},
}


@router.post(
    "/register",
    status_code=201,
    response_model=UserResponse,
    dependencies=[Depends(require_json)],
    responses={
        **input_errors,
        409: {"model": ErrorResponse, "description": "Email already registered"},
    },
)
def register_user(data: RegisterRequest, request: Request) -> UserResponse:
    return register(request.app.state.database, data)


@router.post(
    "/login",
    response_model=LoginResponse,
    dependencies=[Depends(require_json)],
    responses={**input_errors, 401: {"model": ErrorResponse, "description": "Invalid credentials"}},
)
def login_user(data: LoginRequest, request: Request) -> LoginResponse:
    return login(request.app.state.database, request.app.state.settings, data)


@router.get(
    "/me",
    response_model=UserResponse,
    responses={401: {"model": ErrorResponse, "description": "Authentication required"}},
)
def me(user: Annotated[UserResponse, Depends(current_user)]) -> UserResponse:
    return user
