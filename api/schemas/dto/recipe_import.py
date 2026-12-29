from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from api.schemas.dto.recipe import RecipeCreate
from api.schemas.orm.recipe_import import ImportKind, ImportStatus


class ImportUrlRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2000)


class ImportResponse(BaseModel):
    id: str
    kind: ImportKind
    status: ImportStatus
    url: Optional[str]
    photo_ids: list[str]
    recipe_id: Optional[str]
    method: Optional[str]
    message: Optional[str]
    created_at: datetime
    updated_at: datetime


class ImportCompleteRequest(BaseModel):
    """What an agent sends back once it has read the photos (or the page)."""

    recipe: RecipeCreate


class ImportFailRequest(BaseModel):
    message: str = Field(min_length=1, max_length=500)
