from typing import Optional

from pydantic import BaseModel, Field

from api.schemas.orm.family import ChildGroup


class SettingsResponse(BaseModel):
    child_groups: list[ChildGroup]
    default_months_out: int = Field(default=3, ge=1, le=24)


class SettingsUpdateRequest(BaseModel):
    child_groups: Optional[list[ChildGroup]] = None
    default_months_out: Optional[int] = Field(default=None, ge=1, le=24)


class Member(BaseModel):
    id: str
    name: str
    email: str


class FamilyResponse(BaseModel):
    id: str
    name: str
    members: list[Member]


class FamilyUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class InviteResponse(BaseModel):
    code: str
    expires_in_days: int


class JoinRequest(BaseModel):
    code: str = Field(min_length=6, max_length=40)
