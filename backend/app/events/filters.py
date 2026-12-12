import re
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import Request
from pydantic import BaseModel, ConfigDict, ValidationInfo, field_validator, model_validator

from app.errors import ApiError
from app.events.schemas import Category, Name, Price, Venue


def date_bound(value: str, upper: bool) -> tuple[datetime, bool]:
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        instant = datetime.combine(date.fromisoformat(value), time.min, ZoneInfo("Asia/Kolkata"))
        if upper:
            instant += timedelta(days=1)
        return instant.astimezone(UTC), upper
    instant = datetime.fromisoformat(value)
    if instant.utcoffset() is None:
        raise ValueError("Use a date or aware timestamp")
    return instant.astimezone(UTC), False


def unique_query_parameters(request: Request) -> None:
    names = [key for key, _ in request.query_params.multi_items()]
    if len(names) != len(set(names)):
        raise ApiError(422, "VALIDATION_ERROR", "Query parameters must not be repeated.")


class CatalogueQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: Literal["upcoming", "all"] = "upcoming"


class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name | None = None
    venue: Venue | None = None
    category: Category | None = None
    date_from: str | None = None
    date_to: str | None = None
    price_min: Price | None = None
    price_max: Price | None = None

    @field_validator("date_from", "date_to")
    @classmethod
    def valid_date(cls, value: str | None, info: ValidationInfo) -> str | None:
        if value is not None:
            try:
                date_bound(value, upper=info.field_name == "date_to")
            except ValueError, OverflowError:
                raise ValueError("Use a valid date or aware timestamp") from None
        return value

    @model_validator(mode="after")
    def ordered_ranges(self) -> SearchFilters:
        if (
            self.price_min is not None
            and self.price_max is not None
            and self.price_min > self.price_max
        ):
            raise ApiError(422, "INVALID_RANGE", "Minimum price must not exceed maximum price.")
        if self.date_from is not None and self.date_to is not None:
            lower, _ = date_bound(self.date_from, upper=False)
            upper, exclusive = date_bound(self.date_to, upper=True)
            if lower > upper or (exclusive and lower == upper):
                raise ApiError(422, "INVALID_RANGE", "The date interval is empty or reversed.")
        return self
