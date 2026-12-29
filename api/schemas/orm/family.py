from datetime import datetime, timezone
from typing import Optional

from beanie import Document
from pydantic import BaseModel, Field


class ChildGroup(BaseModel):
    id: str
    name: str
    abbreviation: str
    color: str


class Family(Document):
    """The people who share one calendar, recipe box and set of plans."""

    name: str
    child_groups: list[ChildGroup] = Field(default_factory=list)
    default_months_out: int = Field(default=3, ge=1, le=24)
    invite_code: Optional[str] = None
    invite_expires_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "families"
