"""Browser transport only; JWT validation and current-role lookup stay shared."""

import hashlib
import hmac
from datetime import UTC, datetime

import jwt
from fastapi import Request, Response
from pydantic import BaseModel

from app.auth.schemas import UserResponse
from app.config import Settings
from app.errors import ApiError


class BrowserSession(BaseModel):
    user: UserResponse
    expires_at: datetime
    csrf_token: str


def cookie_name(settings: Settings) -> str:
    return "__Host-evently_session" if settings.environment == "production" else "evently_session"


def csrf_value(token: str, settings: Settings) -> str:
    return hmac.new(
        settings.jwt_secret.get_secret_value().encode(),
        b"evently-browser-csrf-v1\0" + token.encode(),
        hashlib.sha256,
    ).hexdigest()


def require_browser_origin(request: Request) -> None:
    if request.headers.get("origin") not in request.app.state.settings.cors_origins:
        raise ApiError(403, "CSRF_REJECTED", "The browser request could not be verified.")


def require_cookie_csrf(request: Request) -> None:
    require_browser_origin(request)
    settings = request.app.state.settings
    token = request.cookies.get(cookie_name(settings), "")
    supplied = request.headers.get("x-csrf-token", "")
    if not token or not hmac.compare_digest(
        supplied.encode(), csrf_value(token, settings).encode()
    ):
        raise ApiError(403, "CSRF_REJECTED", "The browser request could not be verified.")


def session_response(token: str, user: UserResponse, settings: Settings) -> BrowserSession:
    # Called only after login or current_user has verified this exact token.
    claims = jwt.decode(token, options={"verify_signature": False})
    return BrowserSession(
        user=user,
        expires_at=datetime.fromtimestamp(claims["exp"], UTC),
        csrf_token=csrf_value(token, settings),
    )


def set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        cookie_name(settings),
        token,
        max_age=1800,
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
        path="/",
    )
