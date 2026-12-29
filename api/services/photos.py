import logging
from typing import Optional
from uuid import uuid4

from api.config import get_settings
from api.schemas.orm.photo import Photo
from api.schemas.orm.user import User
from api.services.storage import get_storage

logger = logging.getLogger(__name__)


class PhotoError(Exception):
    """The upload was not a usable image. The message is safe to show."""


def sniff_image(data: bytes) -> Optional[tuple[str, str]]:
    """Return (content_type, extension) from the file's first bytes, or None."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg", "jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png", "png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif", "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", "webp"
    return None


async def save_photo(
    user: User,
    data: bytes,
    filename: Optional[str] = None,
    recipe_id: Optional[str] = None,
    import_id: Optional[str] = None,
) -> Photo:
    settings = get_settings()
    if not data:
        raise PhotoError("That file is empty.")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise PhotoError(f"That picture is larger than {settings.max_upload_mb} MB.")
    sniffed = sniff_image(data)
    if sniffed is None:
        raise PhotoError("That doesn't look like a picture. Use a JPG, PNG, WebP or GIF.")
    content_type, ext = sniffed

    photo_id = uuid4().hex
    key = f"photos/{user.family_id}/{photo_id}.{ext}"
    await get_storage().save(key, data, content_type)
    photo = Photo(
        family_id=user.family_id,
        recipe_id=recipe_id,
        import_id=import_id,
        storage_key=key,
        content_type=content_type,
        size=len(data),
        filename=(filename or "")[:200] or None,
    )
    await photo.insert()
    return photo


async def delete_photo(photo: Photo) -> None:
    try:
        await get_storage().delete(photo.storage_key)
    except Exception:
        logger.warning("Could not delete stored file for photo %s", photo.id, exc_info=True)
    await photo.delete()
