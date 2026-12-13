from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

MAX_RESERVED_SEATS = 2000


class SeatingLayout(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rows: Annotated[int, Field(strict=True, ge=1, le=50)]
    columns: Annotated[int, Field(strict=True, ge=1, le=40)]


class SeatReference(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    label: str


class SeatAvailability(SeatReference):
    row_number: int
    seat_number: int
    available: bool
