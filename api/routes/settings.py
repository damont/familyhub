from fastapi import APIRouter, Depends

from api.schemas.dto.family import SettingsResponse, SettingsUpdateRequest
from api.schemas.orm.user import User
from api.services.families import get_family
from api.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=SettingsResponse)
async def get_settings(user: User = Depends(get_current_user)):
    """The family's children and how far ahead the calendar shows."""
    family = await get_family(user)
    return SettingsResponse(child_groups=family.child_groups, default_months_out=family.default_months_out)


@router.put("", response_model=SettingsResponse)
async def update_settings(data: SettingsUpdateRequest, user: User = Depends(get_current_user)):
    family = await get_family(user)
    if data.child_groups is not None:
        family.child_groups = data.child_groups
    if data.default_months_out is not None:
        family.default_months_out = data.default_months_out
    await family.save()
    return SettingsResponse(child_groups=family.child_groups, default_months_out=family.default_months_out)
