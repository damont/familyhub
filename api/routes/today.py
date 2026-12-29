from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.schemas.dto.camp import Deadline
from api.schemas.dto.trip import TripResponse
from api.schemas.dto.week import WeekMeal, WeekResponse
from api.schemas.orm.user import User
from api.services import camps, trips, weeks
from api.utils.auth import get_current_user
from api.utils.dates import DAY_NAMES

router = APIRouter()


class Event(BaseModel):
    title: str
    time: Optional[str] = None
    detail: Optional[str] = None
    kind: str  # "plan", "event", "sport" or "camp"


class Today(BaseModel):
    date: date
    events: list[Event]
    dinner: Optional[WeekMeal]
    week: WeekResponse
    deadlines: list[Deadline]  # camp dates in the next 60 days
    next_trip: Optional[TripResponse]
    camp_gaps: int


@router.get("", response_model=Today)
async def today(day: Optional[date] = None, user: User = Depends(get_current_user)):
    """One day at a glance. Send `day` as your local date."""
    day = day or date.today()
    week = await weeks.response(user, await weeks.get_or_create(user, datetime(day.year, day.month, day.day)))
    name = DAY_NAMES[day.weekday()]
    events = [Event(title=p.title, time=p.time, detail=p.description, kind="plan") for p in week.weekend_plans if p.day == name]
    events += [Event(title=e.title, time=e.time, detail=e.description, kind="event") for e in week.weekday_events if e.day == name]
    events += [Event(title=f"{s.child_name}: {s.sport}", time=s.time, detail=s.location, kind="sport")
               for s in week.sports if s.day.lower() == name]
    if day.weekday() < 5:
        events += [Event(title=f"{c.child_name}: {c.camp_name}", kind="camp", detail=c.status)
                   for c in week.camps if c.status != "waitlist"]
    plan = await camps.plan(user, None, None)
    upcoming = [t for t in await trips.list_trips(user) if (t.end_date or t.start_date or day) >= day]
    upcoming.sort(key=lambda t: t.start_date or date.max)
    return Today(
        date=day,
        events=events,
        dinner=next((m for m in week.meals if m.date == day), None),
        week=week,
        deadlines=[d for d in plan.deadlines if d.date <= day + timedelta(days=60)],
        next_trip=upcoming[0] if upcoming else None,
        camp_gaps=len(plan.gaps),
    )
