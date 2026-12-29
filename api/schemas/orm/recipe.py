from datetime import datetime, timezone
from typing import Literal, Optional

from beanie import Document, Indexed
from pydantic import BaseModel, Field

SourceKind = Literal["manual", "url", "image", "agent"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Ingredient(BaseModel):
    """One ingredient line. `raw` is the line as written; the rest is parsed from it."""

    raw: str
    quantity: Optional[str] = None
    unit: Optional[str] = None
    name: Optional[str] = None
    note: Optional[str] = None
    group: Optional[str] = None  # e.g. "For the sauce"


class Step(BaseModel):
    text: str
    group: Optional[str] = None


class RecipeSource(BaseModel):
    kind: SourceKind = "manual"
    url: Optional[str] = None
    site: Optional[str] = None
    author: Optional[str] = None
    import_id: Optional[str] = None


class Recipe(Document):
    family_id: Indexed(str)
    title: str
    description: Optional[str] = None
    ingredients: list[Ingredient] = Field(default_factory=list)
    steps: list[Step] = Field(default_factory=list)
    prep_minutes: Optional[int] = None
    cook_minutes: Optional[int] = None
    total_minutes: Optional[int] = None
    servings: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    cuisine: Optional[str] = None
    notes: Optional[str] = None
    source: RecipeSource = Field(default_factory=RecipeSource)
    photo_ids: list[str] = Field(default_factory=list)  # first one is the cover
    favorite: bool = False
    rating: Optional[int] = None
    needs_review: bool = False  # true for recipes an import or agent created, until the user checks them
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "recipes"
