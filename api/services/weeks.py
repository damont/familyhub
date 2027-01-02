from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from api.schemas.dto.week import (
    EventCreateRequest,
    EventCreateResponse,
    WeekCamp,
    WeekMeal,
    WeekResponse,
    WeekUpdateRequest,
)
from api.schemas.orm.camp import Camp, CampWeek
from api.schemas.orm.meal import Meal
from api.schemas.orm.user import User
from api.schemas.orm.week import Week, WeekdayEvent, WeekendPlan
from api.services.families import get_family
from api.utils.dates import DAY_NAMES, get_week_end, get_week_start, mondays

MAX_WEEKS = 110  # two years and a bit


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _find(user: User, start: datetime):
    return await Week.find_one(Week.family_id == user.family_id, Week.week_start == start)


async def get_or_create(user: User, week_start: datetime) -> Week:
    start = get_week_start(week_start)
    week = await _find(user, start)
    if week is None:
        week = Week(week_start=start, week_end=get_week_end(start), family_id=user.family_id)
        try:
            await week.insert()
        except DuplicateKeyError:  # another request made it first
            week = await _find(user, start)
    return week


async def responses(user: User, weeks: list[Week]) -> list[WeekResponse]:
    """Weeks plus what the camp and meal planners have for them."""
    if not weeks:
        return []
    first, last = weeks[0].week_start.date(), weeks[-1].week_start.date() + timedelta(days=6)
    family = await get_family(user)
    kids = {g.id: g.name for g in family.child_groups}
    camps = {str(c.id): c.name for c in await Camp.find(Camp.family_id == user.family_id).to_list()}
    slots = await CampWeek.find({"family_id": user.family_id, "status": {"$in": ["booked", "paid", "waitlist"]},
                                 "week_start": {"$gte": first.isoformat(), "$lte": last.isoformat()}}).to_list()
    meals = await Meal.find({"family_id": user.family_id,
                             "date": {"$gte": first.isoformat(), "$lte": last.isoformat()}}).sort([("date", 1)]).to_list()
    out = []
    for week in weeks:
        start = week.week_start.date()
        end = start + timedelta(days=6)
        response = WeekResponse.model_validate(week)
        response.camps = [
            WeekCamp(child_name=kids.get(s.child_id, s.child_id), camp_name=camps.get(s.camp_id or "", "Camp"), status=s.status)
            for s in slots if s.week_start == start.isoformat()
        ]
        response.meals = [
            WeekMeal(date=date.fromisoformat(m.date), title=m.title, recipe_id=m.recipe_id)
            for m in meals if start.isoformat() <= m.date <= end.isoformat()
        ]
        out.append(response)
    return out


async def response(user: User, week: Week) -> WeekResponse:
    return (await responses(user, [week]))[0]


async def by_range(user: User, start_date: datetime, end_date: datetime) -> list[Week]:
    """Every week overlapping the range, creating any that don't exist."""
    wanted = mondays(get_week_start(start_date).date(), get_week_start(end_date).date())
    if len(wanted) > MAX_WEEKS:
        raise HTTPException(status_code=422, detail=f"Ask for at most {MAX_WEEKS} weeks at a time.")
    return [await get_or_create(user, datetime(d.year, d.month, d.day)) for d in wanted]


async def update(user: User, week_start: datetime, data: WeekUpdateRequest) -> Week:
    week = await get_or_create(user, week_start)
    changes = data.model_dump(exclude_unset=True)
    if changes:
        changes["updated_at"] = _now()
        await week.update({"$set": changes})
        await week.sync()
    return week


async def add_event(user: User, data: EventCreateRequest) -> EventCreateResponse:
    """Append one event, leaving the rest of the week alone. Sending it again adds nothing."""
    week = await get_or_create(user, datetime(data.date.year, data.date.month, data.date.day))
    day = DAY_NAMES[data.date.weekday()]

    def same(event) -> bool:
        return (event.day == day and event.title.strip().casefold() == data.title.casefold()
                and (event.time or "").strip().casefold() == (data.time or "").strip().casefold())

    existing = next((e for e in [*week.weekday_events, *week.weekend_plans] if same(e)), None)
    event = existing
    if event is None:
        weekend = data.date.weekday() >= 5
        field, model = ("weekend_plans", WeekendPlan) if weekend else ("weekday_events", WeekdayEvent)
        event = model(title=data.title, day=day, time=data.time, description=data.description)
        # $push, so another write at the same moment is not overwritten.
        await week.update({"$push": {field: event.model_dump()}, "$set": {"updated_at": _now()}})
    return EventCreateResponse(created=existing is None, date=data.date, week_start=week.week_start, day=day,
                               title=event.title, time=event.time, description=event.description)


async def set_html_page(user: User, week_start: datetime, html: str) -> Week:
    week = await get_or_create(user, week_start)
    now = _now()
    await week.update({"$set": {"html_page": html, "html_page_updated_at": now, "updated_at": now}})
    await week.sync()
    return week


async def delete_html_page(user: User, week_start: datetime) -> bool:
    week = await _find(user, get_week_start(week_start))
    if week is None or not week.has_html_page:
        return False
    await week.update({"$set": {"html_page": None, "html_page_updated_at": None, "updated_at": _now()}})
    return True


async def delete(user: User, week_start: datetime) -> bool:
    week = await _find(user, get_week_start(week_start))
    if week:
        await week.delete()
        return True
    return False
