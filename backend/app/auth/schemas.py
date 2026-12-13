from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    StringConstraints,
)

from app.text import database_text

Password = Annotated[str, StringConstraints(strict=True, min_length=8, max_length=128)]


def normalize_email(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Email must be a string")
    normalized = value.strip().lower()
    if len(normalized) > 254:
        raise ValueError("Email is too long")
    return normalized


NormalizedEmail = Annotated[EmailStr, BeforeValidator(normalize_email), AfterValidator(str.lower)]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[
        str,
        StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=100),
        AfterValidator(database_text),
    ]
    email: NormalizedEmail
    password: Password


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    email: str
    role: Literal["customer", "admin"]
    created_at: datetime


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail
    password: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=128)]


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = 1800
    user: UserResponse
