from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.auth.browser import (
    BrowserSession,
    cookie_name,
    require_browser_origin,
    require_cookie_csrf,
    session_response,
    set_session_cookie,
)
from app.auth.dependencies import current_user
from app.auth.schemas import LoginRequest, LoginResponse, RegisterRequest, UserResponse
from app.auth.service import login, register
from app.errors import ApiError, ErrorResponse
from app.http import require_json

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


@router.post(
    "/session",
    response_model=BrowserSession,
    dependencies=[Depends(require_browser_origin), Depends(require_json)],
    responses={**input_errors, 401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
def browser_login(data: LoginRequest, request: Request, response: Response) -> BrowserSession:
    settings = request.app.state.settings
    result = login(request.app.state.database, settings, data)
    set_session_cookie(response, result.access_token, settings)
    response.headers["Cache-Control"] = "no-store"
    return session_response(result.access_token, result.user, settings)


@router.get("/session", response_model=BrowserSession, responses={401: {"model": ErrorResponse}})
def browser_session(
    request: Request, response: Response, user: Annotated[UserResponse, Depends(current_user)]
) -> BrowserSession:
    settings = request.app.state.settings
    token = request.cookies.get(cookie_name(settings))
    # This endpoint restores cookies only; /me remains available to Bearer clients.
    if not token or "authorization" in request.headers:
        raise ApiError(401, "UNAUTHENTICATED", "Authentication is required.")
    response.headers["Cache-Control"] = "no-store"
    return session_response(token, user, settings)


@router.delete(
    "/session",
    status_code=204,
    dependencies=[Depends(require_browser_origin)],
    responses={403: {"model": ErrorResponse}},
)
def browser_logout(request: Request, response: Response) -> None:
    settings = request.app.state.settings
    # Retrying a lost deletion response is safe when no credential remains.
    # Any existing cookie still requires its own CSRF proof, even if expired.
    if cookie_name(settings) in request.cookies:
        require_cookie_csrf(request)
    response.delete_cookie(
        cookie_name(settings),
        path="/",
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
