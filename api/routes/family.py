from fastapi import APIRouter, Depends

from api.schemas.dto.family import FamilyResponse, FamilyUpdate, InviteResponse, JoinRequest, Member
from api.schemas.orm.user import User
from api.services import families as service
from api.utils.auth import get_current_user

router = APIRouter()


async def _response(user: User) -> FamilyResponse:
    family = await service.get_family(user)
    return FamilyResponse(
        id=str(family.id),
        name=family.name,
        members=[Member(id=str(m.id), name=m.display_name or m.email, email=m.email) for m in await service.members(user)],
    )


@router.get("", response_model=FamilyResponse)
async def get_family(user: User = Depends(get_current_user)):
    return await _response(user)


@router.put("", response_model=FamilyResponse)
async def rename_family(data: FamilyUpdate, user: User = Depends(get_current_user)):
    family = await service.get_family(user)
    family.name = data.name.strip()
    await family.save()
    return await _response(user)


@router.post("/invite", response_model=InviteResponse)
async def invite(user: User = Depends(get_current_user)):
    """A single-use code another signed-in person can use to join this family."""
    family = await service.create_invite(user)
    return InviteResponse(code=family.invite_code, expires_in_days=service.INVITE_DAYS)


@router.post("/join", response_model=FamilyResponse)
async def join(data: JoinRequest, user: User = Depends(get_current_user)):
    await service.join(user, data.code.strip())
    return await _response(user)
