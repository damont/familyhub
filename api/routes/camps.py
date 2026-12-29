from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query

from api.schemas.dto.camp import CampInput, CampPlan, CampResponse, CampWeekInput, CampWeekResponse
from api.schemas.orm.user import User
from api.services import camps as service
from api.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=list[CampResponse])
async def list_camps(user: User = Depends(get_current_user)):
    return await service.list_camps(user)


@router.post("", response_model=CampResponse, status_code=201)
async def create_camp(data: CampInput, user: User = Depends(get_current_user)):
    return await service.create(user, data)


@router.get("/plan", response_model=CampPlan)
async def get_plan(
    start: Optional[date] = Query(None, description="First week. Defaults to the coming summer."),
    end: Optional[date] = None,
    user: User = Depends(get_current_user),
):
    """The summer grid: each child's weeks, the gaps, booked cost and coming deadlines."""
    return await service.plan(user, start, end)


@router.put("/weeks", response_model=CampWeekResponse)
async def set_camp_week(data: CampWeekInput, user: User = Depends(get_current_user)):
    """Set what one child does one week. Replaces whatever was there."""
    return await service.set_week(user, data)


@router.delete("/weeks/{child_id}/{week_start}", status_code=204)
async def clear_camp_week(child_id: str, week_start: date, user: User = Depends(get_current_user)):
    await service.clear_week(user, child_id, week_start)


@router.put("/{camp_id}", response_model=CampResponse)
async def update_camp(camp_id: str, data: CampInput, user: User = Depends(get_current_user)):
    """Changes only the fields you send (name is required)."""
    return await service.update(user, camp_id, data)


@router.delete("/{camp_id}", status_code=204)
async def delete_camp(camp_id: str, user: User = Depends(get_current_user)):
    """Also removes the weeks assigned to this camp."""
    await service.delete(user, camp_id)
