import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from beanie import PydanticObjectId
from fastapi import HTTPException, status

from api.schemas.dto.recipe import RecipeCreate
from api.schemas.dto.recipe_import import ImportResponse
from api.schemas.orm.photo import Photo
from api.schemas.orm.recipe import Recipe, RecipeSource
from api.schemas.orm.recipe_import import RecipeImport
from api.schemas.orm.user import User
from api.services import recipes as recipe_service
from api.services import events, scraper, vision
from api.services.photos import PhotoError, save_photo

logger = logging.getLogger(__name__)

# An agent that claimed an import and went quiet loses it after this long.
CLAIM_TIMEOUT = timedelta(minutes=15)
MAX_IMAGES_PER_IMPORT = 8


def to_response(item: RecipeImport) -> ImportResponse:
    return ImportResponse(
        id=str(item.id),
        kind=item.kind,
        status=item.status,
        url=item.url,
        photo_ids=item.photo_ids,
        recipe_id=item.recipe_id,
        method=item.method,
        message=item.message,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def get_owned(user: User, import_id: str) -> RecipeImport:
    try:
        item = await RecipeImport.get(PydanticObjectId(import_id))
    except Exception:
        item = None
    if item is None or item.family_id != user.family_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import not found")
    return item


async def list_for(user: User, status_filter: Optional[str] = None, limit: int = 50) -> list[RecipeImport]:
    clauses: list[dict] = [{"family_id": user.family_id}]
    if status_filter:
        clauses.append({"status": status_filter})
    return await RecipeImport.find({"$and": clauses}).sort([("created_at", -1)]).limit(limit).to_list()


# --- from a link ------------------------------------------------------------


async def import_url(user: User, url: str) -> RecipeImport:
    """Read a recipe page now. If the page can't be read, queue it for an agent instead."""
    try:
        url = await scraper.check_public_url(url)
    except scraper.ScrapeError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    existing = await Recipe.find_one({"family_id": user.family_id, "source.url": url})
    item = RecipeImport(family_id=user.family_id, kind="url", url=url)
    if existing:
        item.status, item.recipe_id, item.method = "done", str(existing.id), "existing"
        item.message = "You already have this recipe."
        await item.insert()
        return item
    await item.insert()

    try:
        html, final_url = await scraper.fetch_html(url)
        extracted = scraper.extract_recipe(html, final_url)
    except scraper.ScrapeError as exc:
        item.message = f"{exc} Waiting for your agent to try."
        await _touch(item)
        return item
    if extracted is None:
        item.message = "No recipe data found on that page. Waiting for your agent to try."
        await _touch(item)
        return item

    image_url = extracted.pop("image_url", None)
    author = extracted.pop("author", None)
    data = RecipeCreate(**extracted)
    recipe = await recipe_service.create(
        user, data, RecipeSource(kind="url", url=url, author=author, import_id=str(item.id)), needs_review=True
    )
    if image_url:
        await _attach_remote_image(user, recipe, image_url)
    item.status, item.recipe_id, item.method = "done", str(recipe.id), "structured-data"
    item.message = None
    await _touch(item)
    return item


async def _attach_remote_image(user: User, recipe: Recipe, image_url: str) -> None:
    """Best effort: keep a copy of the page's picture. Never fails the import."""
    from api.config import get_settings

    try:
        data, _ = await scraper.fetch_image(image_url, get_settings().max_upload_mb * 1024 * 1024)
        photo = await save_photo(user, data, filename=None, recipe_id=str(recipe.id))
    except (scraper.ScrapeError, PhotoError):
        logger.info("Skipped picture for imported recipe %s", recipe.id)
        return
    recipe.photo_ids = [str(photo.id)]
    await recipe.save()


# --- from photos ------------------------------------------------------------


async def queue_images(user: User, files: list[tuple[Optional[str], bytes]]) -> RecipeImport:
    if not files:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Add at least one picture.")
    if len(files) > MAX_IMAGES_PER_IMPORT:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"Up to {MAX_IMAGES_PER_IMPORT} pictures at a time.")
    waiting = "Reading the pictures…" if vision.enabled() else "Waiting for your agent to read the pictures."
    item = RecipeImport(family_id=user.family_id, kind="image", message=waiting)
    await item.insert()
    saved: list[Photo] = []
    try:
        for filename, data in files:
            saved.append(await save_photo(user, data, filename=filename, import_id=str(item.id)))
    except PhotoError as exc:
        for photo in saved:
            from api.services.photos import delete_photo
            await delete_photo(photo)
        await item.delete()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    item.photo_ids = [str(p.id) for p in saved]
    await _touch(item)
    await events.publish("import_queued", {"import_id": str(item.id)})
    return item


# --- agent side -------------------------------------------------------------


async def claim(user: User, import_id: str) -> RecipeImport:
    """Take a queued import. Atomic, so two agents can't both work on one."""
    item = await get_owned(user, import_id)
    return await _claim_item(item)


async def _claim_item(item: RecipeImport) -> RecipeImport:
    now = _now()
    result = await RecipeImport.get_motor_collection().update_one(
        {
            "_id": item.id,
            "family_id": item.family_id,
            "$or": [
                {"status": "queued"},
                {"status": "processing", "claimed_at": {"$lt": now - CLAIM_TIMEOUT}},
            ],
        },
        {"$set": {"status": "processing", "claimed_at": now, "updated_at": now}},
    )
    if result.modified_count != 1:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That import is not waiting for an agent.")
    return await RecipeImport.get(item.id)


async def complete(user: User, import_id: str, data: RecipeCreate, method: str = "agent") -> RecipeImport:
    item = await get_owned(user, import_id)
    if item.status in ("done", "failed"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"That import is already {item.status}.")
    source = RecipeSource(kind=item.kind, url=item.url, import_id=str(item.id))
    recipe = await recipe_service.create(user, data, source, needs_review=True)
    if item.photo_ids:
        recipe.photo_ids = list(item.photo_ids)
        await recipe.save()
        for photo_id in item.photo_ids:
            photo = await recipe_service.get_owned_photo(user, photo_id)
            if photo:
                photo.recipe_id = str(recipe.id)
                await photo.save()
    item.status, item.recipe_id, item.method, item.message = "done", str(recipe.id), method, None
    await _touch(item)
    return item


async def fail(user: User, import_id: str, message: str) -> RecipeImport:
    item = await get_owned(user, import_id)
    if item.status == "done":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That import is already done.")
    item.status, item.message = "failed", message
    await _touch(item)
    return item


async def retry(user: User, import_id: str) -> RecipeImport:
    item = await get_owned(user, import_id)
    stale = item.status == "processing" and item.claimed_at is not None and _aware(item.claimed_at) < _now() - CLAIM_TIMEOUT
    if item.status != "failed" and not stale:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only a failed import can be retried.")
    item.status, item.claimed_at = "queued", None
    item.message = "Reading the pictures…" if item.kind == "image" and vision.enabled() else "Waiting for your agent."
    await _touch(item)
    if item.kind == "image":
        await events.publish("import_queued", {"import_id": str(item.id)})
    return item


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


# --- read by the API's own vision model ---------------------------------------


async def waiting_image_import_ids() -> list[str]:
    """Photo imports nobody is reading: queued, or claimed so long ago the reader must have died."""
    stale = _now() - CLAIM_TIMEOUT
    items = await RecipeImport.find(
        {"kind": "image", "$or": [{"status": "queued"}, {"status": "processing", "claimed_at": {"$lt": stale}}]}
    ).limit(50).to_list()
    return [str(i.id) for i in items]


async def auto_read(import_id: str) -> None:
    """Worker job: read a queued photo import with the configured vision model.

    Claims the import first (atomic), so an agent and this job never both work on it.
    On any failure the import is marked failed with a message the user can read; Retry queues it again.
    """
    try:
        item = await RecipeImport.get(PydanticObjectId(import_id))
        user = await User.find_one(User.family_id == item.family_id) if item else None
        if item is None or user is None:
            return
        try:
            await _claim_item(item)
        except HTTPException:
            return  # an agent got there first
        item = await RecipeImport.get(item.id)
        try:
            images: list[tuple[bytes, str]] = []
            from api.services.storage import get_storage

            for photo_id in item.photo_ids:
                photo = await recipe_service.get_owned_photo(user, photo_id)
                data = await get_storage().load(photo.storage_key) if photo else None
                if photo and data:
                    images.append((data, photo.content_type))
            if not images:
                raise vision.VisionError("The pictures could not be found.")
            recipe = await vision.read_recipe(images)
            await complete(user, import_id, recipe, method="vision")
        except vision.VisionError as exc:
            await fail(user, import_id, str(exc))
    except Exception:  # never leave an import stuck in "processing"
        logger.exception("Automatic reading of import %s failed", import_id)
        try:
            item = await RecipeImport.get(PydanticObjectId(import_id))
            if item and item.status == "processing":
                item.status, item.message = "failed", "Something went wrong reading the pictures. Try again."
                await _touch(item)
        except Exception:
            logger.exception("Could not mark import %s failed", import_id)


async def delete(user: User, import_id: str) -> None:
    item = await get_owned(user, import_id)
    if not item.recipe_id:  # photos that became a recipe's pictures stay with the recipe
        from api.services.photos import delete_photo
        for photo_id in item.photo_ids:
            photo = await recipe_service.get_owned_photo(user, photo_id)
            if photo:
                await delete_photo(photo)
    await item.delete()


async def _touch(item: RecipeImport) -> None:
    item.updated_at = _now()
    await item.save()
