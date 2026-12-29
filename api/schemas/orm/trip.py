from datetime import datetime, timezone
from typing import Literal, Optional

from beanie import Document, Indexed
from pydantic import BaseModel, Field

ItemKind = Literal["booking", "idea", "todo", "packing"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class TripItem(BaseModel):
    id: str
    kind: ItemKind
    title: str
    detail: Optional[str] = None
    cost: Optional[float] = None
    done: bool = False  # booked, decided, finished or packed


class Trip(Document):
    family_id: Indexed(str)
    name: str
    start_date: Optional[str] = None  # "YYYY-MM-DD"
    end_date: Optional[str] = None
    travelers: Optional[str] = None
    budget: Optional[float] = None
    notes: Optional[str] = None
    items: list[TripItem] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "trips"
