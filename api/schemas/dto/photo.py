from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class PhotoResponse(BaseModel):
    id: str
    recipe_id: Optional[str]
    import_id: Optional[str]
    content_type: str
    size: int
    filename: Optional[str]
    created_at: datetime
