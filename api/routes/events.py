from fastapi import APIRouter, Depends

from api.schemas.dto.week import EventCreateRequest, EventCreateResponse
from api.schemas.orm.user import User
from api.services import weeks as service
from api.utils.auth import get_current_user

router = APIRouter()


@router.post("", response_model=EventCreateResponse)
async def add_event(data: EventCreateRequest, user: User = Depends(get_current_user)):
    """Add one event to the calendar by date. Use this to add; it never removes or replaces anything."""
    return await service.add_event(user, data)
