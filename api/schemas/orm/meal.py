from datetime import datetime, timezone
from typing import Optional

from beanie import Document, Indexed
from pydantic import Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Meal(Document):
    family_id: Indexed(str)
    date: str  # "YYYY-MM-DD"; one dinner per day
    title: str
    recipe_id: Optional[str] = None
    note: Optional[str] = None
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "meals"
        indexes = ["date"]


class ShoppingItem(Document):
    family_id: Indexed(str)
    text: str
    checked: bool = False
    recipe_id: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "shopping_items"
