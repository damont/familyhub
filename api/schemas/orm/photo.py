from datetime import datetime, timezone
from typing import Optional

from beanie import Document, Indexed
from pydantic import Field


class Photo(Document):
    """An uploaded image. The bytes live in storage under `storage_key`."""

    family_id: Indexed(str)
    recipe_id: Optional[str] = None
    import_id: Optional[str] = None
    storage_key: str
    content_type: str
    size: int
    filename: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "photos"
