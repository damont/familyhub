from datetime import date, datetime, timezone
from typing import Optional

from beanie import PydanticObjectId
from fastapi import HTTPException

from api.schemas.dto.camp import (
    CampInput,
    CampPlan,
    CampResponse,
    CampWeekInput,
    CampWeekResponse,
    Deadline,
    Gap,
)
from api.schemas.orm.camp import Camp, CampWeek
from api.schemas.orm.user import User
from api.services.families import get_family
from api.utils.dates import monday_of, mondays

COMMITTED = ("booked", "paid")


def to_response(camp: Camp) -> CampResponse:
    return CampResponse(id=str(camp.id), **camp.model_dump(exclude={"id", "family_id", "created_at", "updated_at"}))


def _stored(data: CampInput) -> dict:
    return data.model_dump(mode="json")  # dates become ISO strings


async def get_owned(user: User, camp_id: str) -> Camp:
    camp = await Camp.get(camp_id) if PydanticObjectId.is_valid(camp_id) else None
    if camp is None or camp.family_id != user.family_id:
        raise HTTPException(status_code=404, detail="Camp not found")
    return camp


async def list_camps(user: User) -> list[CampResponse]:
    camps = await Camp.find(Camp.family_id == user.family_id).sort([("name", 1)]).to_list()
    return [to_response(c) for c in camps]


async def create(user: User, data: CampInput) -> CampResponse:
    camp = Camp(family_id=user.family_id, **_stored(data))
    await camp.insert()
    return to_response(camp)


async def update(user: User, camp_id: str, data: CampInput) -> CampResponse:
    camp = await get_owned(user, camp_id)
    for key, value in data.model_dump(mode="json", exclude_unset=True).items():
        setattr(camp, key, value)
    camp.updated_at = datetime.now(timezone.utc)
    await camp.save()
    return to_response(camp)


async def delete(user: User, camp_id: str) -> None:
    camp = await get_owned(user, camp_id)
    await CampWeek.find(CampWeek.family_id == user.family_id, CampWeek.camp_id == camp_id).delete()
    await camp.delete()


async def _slot(user: User, child_id: str, week_start: date) -> Optional[CampWeek]:
    return await CampWeek.find_one(
        CampWeek.family_id == user.family_id,
        CampWeek.child_id == child_id,
        CampWeek.week_start == monday_of(week_start).isoformat(),
    )


def _slot_response(slot: CampWeek, names: dict[str, str]) -> CampWeekResponse:
    return CampWeekResponse(
        child_id=slot.child_id, week_start=date.fromisoformat(slot.week_start), camp_id=slot.camp_id,
        camp_name=names.get(slot.camp_id or ""), status=slot.status, note=slot.note,
    )


async def set_week(user: User, data: CampWeekInput) -> CampWeekResponse:
    family = await get_family(user)
    if data.child_id not in {g.id for g in family.child_groups}:
        raise HTTPException(status_code=422, detail="Unknown child. Add children in family settings first.")
    camp = await get_owned(user, data.camp_id) if data.camp_id else None
    slot = await _slot(user, data.child_id, data.week_start) or CampWeek(
        family_id=user.family_id, child_id=data.child_id, week_start=monday_of(data.week_start).isoformat()
    )
    slot.camp_id, slot.status, slot.note = data.camp_id, data.status, data.note
    slot.updated_at = datetime.now(timezone.utc)
    await slot.save()
    return _slot_response(slot, {data.camp_id: camp.name} if camp else {})


async def clear_week(user: User, child_id: str, week_start: date) -> None:
    slot = await _slot(user, child_id, week_start)
    if slot:
        await slot.delete()


async def plan(user: User, start: Optional[date], end: Optional[date]) -> CampPlan:
    if start is None:
        today = date.today()
        year = today.year if today.month <= 8 else today.year + 1
        start, end = date(year, 6, 14), end or date(year, 8, 27)
    end = end or start
    weeks = mondays(start, end)
    if not weeks or len(weeks) > 30:
        raise HTTPException(status_code=422, detail="Choose between 1 and 30 weeks.")
    family = await get_family(user)
    camps = await Camp.find(Camp.family_id == user.family_id).to_list()
    names = {str(c.id): c.name for c in camps}
    costs = {str(c.id): c.cost_per_week or 0 for c in camps}
    slots = await CampWeek.find(
        {"family_id": user.family_id,
         "week_start": {"$gte": weeks[0].isoformat(), "$lte": weeks[-1].isoformat()}}
    ).to_list()
    covered = {(s.child_id, s.week_start) for s in slots if s.status in (*COMMITTED, "not_needed")}
    deadlines = []
    for camp in camps:
        for kind, value, amount in (("registration", camp.registration_opens, None),
                                    ("deposit", camp.deposit_due, camp.deposit_amount)):
            if value and date.fromisoformat(value) >= date.today():
                deadlines.append(Deadline(date=date.fromisoformat(value), camp_id=str(camp.id),
                                          camp_name=camp.name, kind=kind, amount=amount))
    return CampPlan(
        start=start, end=end, weeks=weeks, children=family.child_groups,
        slots=[_slot_response(s, names) for s in slots],
        gaps=[Gap(child_id=g.id, week_start=w) for w in weeks for g in family.child_groups
              if (g.id, w.isoformat()) not in covered],
        booked_cost=sum(costs.get(s.camp_id or "", 0) for s in slots if s.status in COMMITTED),
        deadlines=sorted(deadlines, key=lambda d: d.date),
    )
