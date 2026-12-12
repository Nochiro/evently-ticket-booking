from datetime import UTC, datetime
from uuid import UUID

import jwt

from app.config import Settings
from app.errors import ApiError


def issue_token(user_id: UUID, settings: Settings) -> str:
    now = int(datetime.now(UTC).timestamp())
    return jwt.encode(
        {
            "sub": str(user_id),
            "iat": now,
            "exp": now + 1800,
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
        },
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )


def token_subject(token: str, settings: Settings) -> UUID:
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={"require": ["sub", "iat", "exp", "iss", "aud"]},
        )
        if type(claims["iat"]) is not int or type(claims["exp"]) is not int:
            raise ValueError("Invalid timestamp types")
        subject = UUID(claims["sub"])
        if str(subject) != claims["sub"]:
            raise ValueError("Invalid subject")
        return subject
    except jwt.InvalidTokenError, ValueError, TypeError, AttributeError:
        raise ApiError(401, "UNAUTHENTICATED", "Authentication is required.") from None
