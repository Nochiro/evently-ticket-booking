from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.auth.dependencies import current_user
from app.auth.schemas import LoginRequest, LoginResponse, RegisterRequest, UserResponse
from app.auth.service import login, register
from app.errors import ApiError


def require_json(request: Request) -> None:
    if (
        request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        != "application/json"
    ):
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Use application/json.")


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register", status_code=201, response_model=UserResponse, dependencies=[Depends(require_json)]
)
def register_user(data: RegisterRequest, request: Request) -> UserResponse:
    return register(request.app.state.database, data)


@router.post("/login", response_model=LoginResponse, dependencies=[Depends(require_json)])
def login_user(data: LoginRequest, request: Request) -> LoginResponse:
    return login(request.app.state.database, request.app.state.settings, data)


@router.get("/me", response_model=UserResponse)
def me(user: Annotated[UserResponse, Depends(current_user)]) -> UserResponse:
    return user
