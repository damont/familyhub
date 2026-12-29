from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from api.schemas.dto.week import (
    WeekHtmlPageResponse,
    WeekHtmlPageUpdateRequest,
    WeekResponse,
    WeekUpdateRequest,
)
from api.schemas.orm.user import User
from api.services import weeks as service
from api.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=list[WeekResponse])
async def get_weeks(
    start_date: datetime = Query(..., description="Start date for the range"),
    end_date: datetime = Query(..., description="End date for the range"),
    user: User = Depends(get_current_user),
):
    """All weeks in a date range, creating any that don't exist. Weeks start on Monday."""
    return await service.responses(user, await service.by_range(user, start_date, end_date))


@router.get("/{week_start}", response_model=WeekResponse)
async def get_week(week_start: datetime, user: User = Depends(get_current_user)):
    return await service.response(user, await service.get_or_create(user, week_start))


@router.put("/{week_start}", response_model=WeekResponse)
async def update_week(week_start: datetime, data: WeekUpdateRequest, user: User = Depends(get_current_user)):
    return await service.response(user, await service.update(user, week_start, data))


@router.get("/{week_start}/page", response_model=WeekHtmlPageResponse)
async def get_week_page(week_start: datetime, user: User = Depends(get_current_user)):
    week = await service.get_or_create(user, week_start)
    if not week.has_html_page:
        raise HTTPException(status_code=404, detail="This week has no HTML page")
    return WeekHtmlPageResponse(week_start=week.week_start, html=week.html_page, updated_at=week.html_page_updated_at)


@router.put("/{week_start}/page", response_model=WeekHtmlPageResponse)
async def update_week_page(week_start: datetime, data: WeekHtmlPageUpdateRequest, user: User = Depends(get_current_user)):
    week = await service.set_html_page(user, week_start, data.html)
    return WeekHtmlPageResponse(week_start=week.week_start, html=week.html_page, updated_at=week.html_page_updated_at)


@router.delete("/{week_start}/page")
async def delete_week_page(week_start: datetime, user: User = Depends(get_current_user)):
    return {"deleted": await service.delete_html_page(user, week_start)}


@router.delete("/{week_start}")
async def delete_week(week_start: datetime, user: User = Depends(get_current_user)):
    return {"deleted": await service.delete(user, week_start)}
