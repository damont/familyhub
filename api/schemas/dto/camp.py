from datetime import date
from typing import Optional

from pydantic import BaseModel, Field

from api.schemas.orm.camp import CampStatus
from api.schemas.orm.family import ChildGroup


class CampInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    url: Optional[str] = Field(default=None, max_length=2000, pattern=r"^https?://")
    location: Optional[str] = None
    ages: Optional[str] = None
    hours: Optional[str] = None
    cost_per_week: Optional[float] = Field(default=None, ge=0)
    registration_opens: Optional[date] = None
    deposit_due: Optional[date] = None
    deposit_amount: Optional[float] = Field(default=None, ge=0)
    notes: Optional[str] = None


class CampResponse(CampInput):
    id: str
    url: Optional[str] = None


class CampWeekInput(BaseModel):
    child_id: str
    week_start: date = Field(description="Any day in the week; stored as its Monday.")
    camp_id: Optional[str] = None
    status: CampStatus = "idea"
    note: Optional[str] = None


class CampWeekResponse(BaseModel):
    child_id: str
    week_start: date
    camp_id: Optional[str]
    camp_name: Optional[str]
    status: CampStatus
    note: Optional[str]


class Deadline(BaseModel):
    date: date
    camp_id: str
    camp_name: str
    kind: str  # "registration" or "deposit"
    amount: Optional[float] = None


class Gap(BaseModel):
    child_id: str
    week_start: date


class CampPlan(BaseModel):
    """The summer at a glance. A gap is a child and week with nothing booked, paid or marked not needed."""

    start: date
    end: date
    weeks: list[date]
    children: list[ChildGroup]
    slots: list[CampWeekResponse]
    gaps: list[Gap]
    booked_cost: float
    deadlines: list[Deadline]
