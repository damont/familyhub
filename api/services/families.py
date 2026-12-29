import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from api.schemas.orm.family import Family
from api.schemas.orm.user import User

INVITE_DAYS = 7


async def ensure_family(user: User) -> User:
    """Everyone has a family, if only of one. Its id is the founder's user id."""
    if user.family_id:
        return user
    if await Family.get(user.id) is None:
        first = (user.display_name or user.email.split("@")[0]).split()[0]
        await Family(id=user.id, name=f"{first}'s family").insert()
    user.family_id = str(user.id)
    await user.save()
    return user


async def get_family(user: User) -> Family:
    family = await Family.get(user.family_id)
    if family is None:
        raise HTTPException(status_code=404, detail="Family not found")
    return family


async def members(user: User) -> list[User]:
    return await User.find(User.family_id == user.family_id).to_list()


async def create_invite(user: User) -> Family:
    family = await get_family(user)
    family.invite_code = secrets.token_urlsafe(9)
    family.invite_expires_at = datetime.now(timezone.utc) + timedelta(days=INVITE_DAYS)
    await family.save()
    return family


async def join(user: User, code: str) -> Family:
    """Move this person into the family that issued the code. Their old data stays with their old family."""
    family = await Family.find_one(Family.invite_code == code)
    expires = family.invite_expires_at if family else None
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if family is None or expires is None or expires < datetime.now(timezone.utc):
        raise HTTPException(status_code=404, detail="That invite code isn't valid any more.")
    user.family_id = str(family.id)
    await user.save()
    family.invite_code = family.invite_expires_at = None  # single use
    await family.save()
    return family
