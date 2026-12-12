from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.schemas import UserResponse
from app.auth.tokens import token_subject
from app.errors import ApiError
from app.users import User

bearer = HTTPBearer(auto_error=False)


def current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> UserResponse:
    if credentials is None:
        raise ApiError(401, "UNAUTHENTICATED", "Authentication is required.")
    subject = token_subject(credentials.credentials, request.app.state.settings)
    with request.app.state.database.session() as session:
        user = session.get(User, subject)
        if user is None:
            raise ApiError(401, "UNAUTHENTICATED", "Authentication is required.")
        return UserResponse.model_validate(user)


def require_admin(user: Annotated[UserResponse, Depends(current_user)]) -> UserResponse:
    if user.role != "admin":
        raise ApiError(403, "FORBIDDEN", "Administrator access is required.")
    return user
