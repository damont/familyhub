from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field

from api.schemas.orm.week import SportsEvent, WeekdayEvent, WeekendPlan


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
    weekend_plans: Optional[list[WeekendPlan]] = None
    weekday_events: Optional[list[WeekdayEvent]] = None
    sports: Optional[list[SportsEvent]] = None
    notes: Optional[str] = None


class WeekHtmlPageResponse(BaseModel):
    week_start: datetime
    html: str
    updated_at: Optional[datetime] = None


class WeekHtmlPageUpdateRequest(BaseModel):
    html: str = Field(..., max_length=2_000_000, description="Full HTML document for the week's page")
