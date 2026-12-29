from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from api.schemas.orm.recipe import Ingredient, SourceKind, Step


class RecipeSourceDto(BaseModel):
    kind: SourceKind = "manual"
    url: Optional[str] = None
    site: Optional[str] = None
    author: Optional[str] = None
    import_id: Optional[str] = None


class RecipeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    ingredients: list[Ingredient] = Field(default_factory=list)
    steps: list[Step] = Field(default_factory=list)
    prep_minutes: Optional[int] = Field(default=None, ge=0, le=100000)
    cook_minutes: Optional[int] = Field(default=None, ge=0, le=100000)
    total_minutes: Optional[int] = Field(default=None, ge=0, le=100000)
    servings: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    cuisine: Optional[str] = None
    notes: Optional[str] = None
    favorite: bool = False
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    source_url: Optional[str] = None  # where it came from, if anywhere


class RecipeUpdate(BaseModel):
    """Every field optional. A list you send replaces the whole list."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    ingredients: Optional[list[Ingredient]] = None
    steps: Optional[list[Step]] = None
    prep_minutes: Optional[int] = Field(default=None, ge=0, le=100000)
    cook_minutes: Optional[int] = Field(default=None, ge=0, le=100000)
    total_minutes: Optional[int] = Field(default=None, ge=0, le=100000)
    servings: Optional[str] = None
    tags: Optional[list[str]] = None
    cuisine: Optional[str] = None
    notes: Optional[str] = None
    favorite: Optional[bool] = None
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    needs_review: Optional[bool] = None
    photo_ids: Optional[list[str]] = None  # reorder, or drop; the first is the cover


class RecipeResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    ingredients: list[Ingredient]
    steps: list[Step]
    prep_minutes: Optional[int]
    cook_minutes: Optional[int]
    total_minutes: Optional[int]
    servings: Optional[str]
    tags: list[str]
    cuisine: Optional[str]
    notes: Optional[str]
    source: RecipeSourceDto
    photo_ids: list[str]
    favorite: bool
    rating: Optional[int]
    needs_review: bool
    created_at: datetime
    updated_at: datetime


class RecipeSummary(BaseModel):
    """What a list or search result shows. Small on purpose."""

    id: str
    title: str
    description: Optional[str]
    tags: list[str]
    total_minutes: Optional[int]
    ingredient_count: int
    cover_photo_id: Optional[str]
    favorite: bool
    rating: Optional[int]
    needs_review: bool
    site: Optional[str]
    created_at: datetime


class RecipeList(BaseModel):
    items: list[RecipeSummary]
    total: int
    skip: int
    limit: int


class TagCount(BaseModel):
    tag: str
    count: int


RecipeSort = Literal["recent", "updated", "title", "time"]
