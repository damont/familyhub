from datetime import date, datetime
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

from api.schemas.orm.week import SportsEvent, WeekdayEvent, WeekendPlan
from api.utils.dates import day_name

# Writes only take a real day. Stored entries are read leniently, so nothing old stops loading.
DayInput = Annotated[
    Literal["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
    BeforeValidator(day_name),
]


class WeekendPlanInput(WeekendPlan):
    day: DayInput


class WeekdayEventInput(WeekdayEvent):
    day: DayInput


class SportsEventInput(SportsEvent):
    day: DayInput


class EventCreateRequest(BaseModel):
    """One thing happening on one date. The server files it under the right week and day."""

    model_config = ConfigDict(extra="forbid")

    date: date
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    time: Optional[str] = Field(default=None, description='As it should read, e.g. "12:00 PM - 4:00 PM".')
    description: Optional[str] = None


class EventCreateResponse(BaseModel):
    created: bool = Field(description="False when the same title and time were already on that date.")
    date: date
    week_start: datetime
    day: str
    title: str
    time: Optional[str] = None
    description: Optional[str] = None


class WeekCamp(BaseModel):
    child_name: str
    camp_name: str
    status: str


class WeekMeal(BaseModel):
    date: date
    title: str
    recipe_id: Optional[str] = None


class WeekResponse(BaseModel):
    week_start: datetime
    week_end: datetime
    children_present: list[str]
    weekend_plans: list[WeekendPlan]
    weekday_events: list[WeekdayEvent]
    sports: list[SportsEvent]
    notes: Optional[str]
    has_html_page: bool = False
    html_page_updated_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    camps: list[WeekCamp] = Field(default_factory=list, description="From the camp planner. Read only here.")
    meals: list[WeekMeal] = Field(default_factory=list, description="From the meal planner. Read only here.")

    model_config = {"from_attributes": True}


class WeekUpdateRequest(BaseModel):
    """Every field optional. A list you send replaces the whole list."""

    children_present: Optional[list[str]] = None
    weekend_plans: Optional[list[WeekendPlanInput]] = None
    weekday_events: Optional[list[WeekdayEventInput]] = None
    sports: Optional[list[SportsEventInput]] = None
    notes: Optional[str] = None


class WeekHtmlPageResponse(BaseModel):
    week_start: datetime
    html: str
    updated_at: Optional[datetime] = None


class WeekHtmlPageUpdateRequest(BaseModel):
    html: str = Field(..., max_length=2_000_000, description="Full HTML document for the week's page")
