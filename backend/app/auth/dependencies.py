from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import OperationalError

from app.auth.browser import cookie_name, require_cookie_csrf
from app.auth.schemas import UserResponse
from app.auth.tokens import token_subject
from app.errors import ApiError, temporarily_unavailable
from app.users import User

bearer = HTTPBearer(auto_error=False)


def current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> UserResponse:
    if "authorization" in request.headers:
        if credentials is None:
            raise ApiError(401, "UNAUTHENTICATED", "Authentication is required.")
        token = credentials.credentials
    else:
        token = request.cookies.get(cookie_name(request.app.state.settings))
    if not token:
        raise ApiError(401, "UNAUTHENTICATED", "Authentication is required.")
    subject = token_subject(token, request.app.state.settings)
    if "authorization" not in request.headers and request.method not in {"GET", "HEAD", "OPTIONS"}:
        require_cookie_csrf(request)
    try:
        with request.app.state.database.session() as session:
            user = session.get(User, subject)
            if user is None:
                raise ApiError(401, "UNAUTHENTICATED", "Authentication is required.")
            return UserResponse.model_validate(user)
    except OperationalError:
        raise temporarily_unavailable() from None


def require_admin(user: Annotated[UserResponse, Depends(current_user)]) -> UserResponse:
    if user.role != "admin":
        raise ApiError(403, "FORBIDDEN", "Administrator access is required.")
    return user
