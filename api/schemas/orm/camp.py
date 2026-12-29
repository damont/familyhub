from datetime import datetime, timezone
from typing import Literal, Optional

import pymongo
from beanie import Document, Indexed
from pydantic import Field

CampStatus = Literal["idea", "waitlist", "booked", "paid", "not_needed"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Camp(Document):
    """A camp the family is looking at. Dates are "YYYY-MM-DD" strings."""

    family_id: Indexed(str)
    name: str
    url: Optional[str] = None
    location: Optional[str] = None
    ages: Optional[str] = None
    hours: Optional[str] = None
    cost_per_week: Optional[float] = None
    registration_opens: Optional[str] = None
    deposit_due: Optional[str] = None
    deposit_amount: Optional[float] = None
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "camps"


class CampWeek(Document):
    """What one child is doing one week of the summer."""

    family_id: str
    child_id: str  # a child group id from the family settings
    week_start: str  # Monday
    camp_id: Optional[str] = None
    status: CampStatus = "idea"
    note: Optional[str] = None
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "camp_weeks"
        indexes = [
            pymongo.IndexModel([("family_id", 1), ("child_id", 1), ("week_start", 1)], unique=True, name="one_per_child_week"),
        ]
