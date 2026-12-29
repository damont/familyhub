from datetime import datetime, timezone
from typing import Optional

import pymongo
from beanie import Document, Indexed
from pydantic import Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Document):
    email: Indexed(str, unique=True)
    display_name: Optional[str] = None
    hashed_password: Optional[str] = None
    google_sub: Optional[str] = None
    email_verified: bool = True
    family_id: Optional[str] = None  # the data this person shares; set on first use
    is_active: bool = True
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "users"
        indexes = [
            "family_id",
            pymongo.IndexModel(
                [("google_sub", pymongo.ASCENDING)],
                unique=True,
                # Only index real values: users who never used Google have google_sub = null.
                partialFilterExpression={"google_sub": {"$type": "string"}},
                name="google_sub_unique_partial",
            ),
        ]
