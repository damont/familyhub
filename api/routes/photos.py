from fastapi import APIRouter, Depends, HTTPException, Response, status

from api.schemas.orm.user import User
from api.services import recipes as recipe_service
from api.services.storage import get_storage
from api.utils.auth import get_current_user

router = APIRouter()


@router.get("/{photo_id}")
async def get_photo(photo_id: str, user: User = Depends(get_current_user)):
    """The picture itself (image bytes). Only its owner can fetch it."""
    photo = await recipe_service.get_owned_photo(user, photo_id)
    data = await get_storage().load(photo.storage_key) if photo else None
    if photo is None or data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found")
    return Response(
        content=data,
        media_type=photo.content_type,
        headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"},
    )
