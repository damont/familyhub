from datetime import datetime, timezone
from typing import Annotated, Optional

import pymongo
from beanie import Document
from pydantic import BaseModel, BeforeValidator, Field

from api.utils.dates import day_name


def _now() -> datetime:
    return datetime.now(timezone.utc)


# Stored entries and agents also say "Wednesday" or "Wednesday, December 30".
Day = Annotated[str, BeforeValidator(day_name)]


class WeekendPlan(BaseModel):
    title: str
    description: Optional[str] = None
    day: Day  # "saturday" or "sunday"
    time: Optional[str] = None


class WeekdayEvent(BaseModel):
    title: str
    description: Optional[str] = None
    day: Day  # "monday" .. "friday"
    time: Optional[str] = None


class SportsEvent(BaseModel):
    child_name: str
    sport: str
    day: Day
    time: str
    location: str


class Week(Document):
    week_start: datetime  # Monday
    week_end: datetime  # Sunday
    family_id: str
    children_present: list[str] = Field(default_factory=list)
    weekend_plans: list[WeekendPlan] = Field(default_factory=list)
    weekday_events: list[WeekdayEvent] = Field(default_factory=list)
    sports: list[SportsEvent] = Field(default_factory=list)
    notes: Optional[str] = None
    html_page: Optional[str] = None  # a standalone page for the week, written by agents
    html_page_updated_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    @property
    def has_html_page(self) -> bool:
        return bool(self.html_page and self.html_page.strip())

    class Settings:
        name = "weeks"
        indexes = [
            pymongo.IndexModel([("family_id", 1), ("week_start", 1)], unique=True, name="family_week"),
        ]
