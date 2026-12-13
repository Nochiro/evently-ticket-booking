import re
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationInfo,
    field_serializer,
    field_validator,
    model_validator,
)

from app.seating.schemas import SeatingLayout

MAX_SEATS = 2147483647


def event_code(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Code must be a string")
    code = value.strip().upper()
    if not 1 <= len(code) <= 40 or not code.isprintable():
        raise ValueError("Invalid event code")
    return code


def money(value: object) -> Decimal:
    if isinstance(value, str):
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", value):
            raise ValueError("Invalid decimal string")
    elif type(value) not in (int, Decimal):
        raise ValueError("Price must be an exact number or decimal string")
    amount = Decimal(value)
    if not amount.is_finite() or not 0 <= amount <= Decimal("99999999.99"):
        raise ValueError("Price outside bounds")
    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Price has fractional paise")
    return abs(amount) if amount == 0 else amount


def timestamp_text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Use an aware timestamp string")
    return value


def database_text(value: str) -> str:
    if "\x00" in value:
        raise ValueError("Text cannot contain NUL")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise ValueError("Use valid Unicode text") from None
    return value


Code = Annotated[str, BeforeValidator(event_code)]
Price = Annotated[Decimal, BeforeValidator(money)]
EventTime = Annotated[
    AwareDatetime,
    BeforeValidator(timestamp_text),
    AfterValidator(lambda value: value.astimezone(UTC)),
]
Name = Annotated[
    str,
    StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=160),
    AfterValidator(database_text),
]
Venue = Annotated[
    str,
    StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=200),
    AfterValidator(database_text),
]
Category = Annotated[
    str,
    StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=60),
    AfterValidator(database_text),
]
Description = Annotated[
    str, StringConstraints(strict=True, max_length=5000), AfterValidator(database_text)
]


class EventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_code: Code
    name: Name
    venue: Venue
    category: Category
    description: Description | None = None
    event_datetime: EventTime
    ticket_price: Price
    available_seats: Annotated[int, Field(strict=True, ge=0, le=MAX_SEATS)]
    seating_mode: Literal["general_admission", "reserved"] = "general_admission"
    seating_layout: SeatingLayout | None = None

    @model_validator(mode="after")
    def valid_seating(self) -> EventCreate:
        if self.seating_mode == "reserved":
            if (
                self.seating_layout is None
                or self.available_seats != self.seating_layout.rows * self.seating_layout.columns
            ):
                raise ValueError("Reserved capacity must match rows times columns")
        elif self.seating_layout is not None:
            raise ValueError("General admission has no seating layout")
        return self


class EventUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_code: Code | None = None
    name: Name | None = None
    venue: Venue | None = None
    category: Category | None = None
    description: Description | None = None
    event_datetime: EventTime | None = None
    ticket_price: Price | None = None

    @field_validator("*")
    @classmethod
    def only_description_can_be_null(cls, value: object, info: ValidationInfo) -> object:
        if value is None and info.field_name != "description":
            raise ValueError("This field cannot be null")
        return value

    @model_validator(mode="after")
    def nonempty_update(self) -> EventUpdate:
        if not self.model_fields_set:
            raise ValueError("Provide an editable field")
        return self


class AddSeats(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seats: Annotated[int, Field(strict=True, gt=0, le=MAX_SEATS)]


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    event_code: str
    name: str
    venue: str
    category: str
    description: str | None
    event_datetime: datetime
    ticket_price: Decimal
    currency: Literal["INR"] = "INR"
    total_capacity: int
    available_seats: int
    seating_mode: Literal["general_admission", "reserved"]
    seat_columns: int | None
    created_at: datetime
    updated_at: datetime

    @field_serializer("ticket_price")
    def serialize_price(self, value: Decimal) -> str:
        return format(value, ".2f")
