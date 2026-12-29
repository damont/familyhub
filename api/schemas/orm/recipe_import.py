from datetime import datetime, timezone
from typing import Literal, Optional

from beanie import Document, Indexed
from pydantic import Field

ImportKind = Literal["url", "image"]
# queued: waiting for a reader (the API's vision model or an agent) · processing: claimed · done · failed
ImportStatus = Literal["queued", "processing", "done", "failed"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class RecipeImport(Document):
    """A request to turn a link or some photos into a recipe."""

    family_id: Indexed(str)
    kind: ImportKind
    status: ImportStatus = "queued"
    url: Optional[str] = None
    photo_ids: list[str] = Field(default_factory=list)
    recipe_id: Optional[str] = None
    method: Optional[str] = None  # "structured-data" (page data), "vision" (API's own model), "agent" or "existing"
    message: Optional[str] = None  # why it is queued, or why it failed
    claimed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "recipe_imports"
