from fastapi import Request

from app.errors import ApiError


def require_json(request: Request) -> None:
    if (
        request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        != "application/json"
    ):
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Use application/json.")
