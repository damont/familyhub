import re
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

from beanie import PydanticObjectId
from fastapi import HTTPException, status

from api.schemas.dto.recipe import (
    RecipeCreate,
    RecipeList,
    RecipeResponse,
    RecipeSourceDto,
    RecipeSummary,
    RecipeUpdate,
    TagCount,
)
from api.schemas.orm.photo import Photo
from api.schemas.orm.recipe import Ingredient, Recipe, RecipeSource, Step
from api.schemas.orm.user import User
from api.services.ingredients import normalize
from api.services.photos import delete_photo


# --- shaping ----------------------------------------------------------------


def clean_tags(tags: list[str]) -> list[str]:
    seen: list[str] = []
    for tag in tags:
        cleaned = re.sub(r"\s+", " ", tag).strip().lower()[:40]
        if cleaned and cleaned not in seen:
            seen.append(cleaned)
    return seen[:30]


def clean_ingredients(items: list[Ingredient]) -> list[Ingredient]:
    return [normalize(i) for i in items if i.raw.strip() or i.name]


def clean_steps(items: list[Step]) -> list[Step]:
    return [Step(text=s.text.strip(), group=s.group) for s in items if s.text.strip()]


def site_of(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    host = urlparse(url).hostname or ""
    return host[4:] if host.startswith("www.") else host or None


def to_response(recipe: Recipe) -> RecipeResponse:
    return RecipeResponse(
        id=str(recipe.id),
        title=recipe.title,
        description=recipe.description,
        ingredients=recipe.ingredients,
        steps=recipe.steps,
        prep_minutes=recipe.prep_minutes,
        cook_minutes=recipe.cook_minutes,
        total_minutes=recipe.total_minutes,
        servings=recipe.servings,
        tags=recipe.tags,
        cuisine=recipe.cuisine,
        notes=recipe.notes,
        source=RecipeSourceDto(**recipe.source.model_dump()),
        photo_ids=recipe.photo_ids,
        favorite=recipe.favorite,
        rating=recipe.rating,
        needs_review=recipe.needs_review,
        created_at=recipe.created_at,
        updated_at=recipe.updated_at,
    )


def to_summary(recipe: Recipe) -> RecipeSummary:
    return RecipeSummary(
        id=str(recipe.id),
        title=recipe.title,
        description=recipe.description,
        tags=recipe.tags,
        total_minutes=recipe.total_minutes,
        ingredient_count=len(recipe.ingredients),
        cover_photo_id=recipe.photo_ids[0] if recipe.photo_ids else None,
        favorite=recipe.favorite,
        rating=recipe.rating,
        needs_review=recipe.needs_review,
        site=recipe.source.site,
        created_at=recipe.created_at,
    )


# --- reads ------------------------------------------------------------------


async def get_owned(user: User, recipe_id: str) -> Recipe:
    try:
        recipe = await Recipe.get(PydanticObjectId(recipe_id))
    except Exception:
        recipe = None
    if recipe is None or recipe.family_id != user.family_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
    return recipe


_SORTS = {
    "recent": [("created_at", -1)],
    "updated": [("updated_at", -1)],
    "title": [("title", 1)],
    "time": [("total_minutes", 1), ("title", 1)],
}


def _term_clause(term: str) -> dict:
    rx = {"$regex": re.escape(term), "$options": "i"}
    return {
        "$or": [
            {"title": rx},
            {"description": rx},
            {"tags": rx},
            {"cuisine": rx},
            {"ingredients.name": rx},
            {"ingredients.raw": rx},
            {"notes": rx},
            {"source.site": rx},
        ]
    }


async def search(
    user: User,
    q: Optional[str] = None,
    tag: Optional[str] = None,
    ingredient: Optional[str] = None,
    favorite: Optional[bool] = None,
    needs_review: Optional[bool] = None,
    max_minutes: Optional[int] = None,
    sort: str = "recent",
    skip: int = 0,
    limit: int = 50,
) -> RecipeList:
    """Every word in `q` must match somewhere (title, tags, ingredients, notes...)."""
    clauses: list[dict] = [{"family_id": user.family_id}]
    for term in (q or "").split():
        clauses.append(_term_clause(term))
    if tag:
        clauses.append({"tags": tag.strip().lower()})
    for item in (ingredient or "").split(","):
        if item.strip():
            rx = {"$regex": re.escape(item.strip()), "$options": "i"}
            clauses.append({"$or": [{"ingredients.name": rx}, {"ingredients.raw": rx}]})
    if favorite is not None:
        clauses.append({"favorite": favorite})
    if needs_review is not None:
        clauses.append({"needs_review": needs_review})
    if max_minutes is not None:
        clauses.append({"total_minutes": {"$ne": None, "$lte": max_minutes}})

    query = Recipe.find({"$and": clauses})
    total = await query.count()
    items = await query.sort(_SORTS.get(sort, _SORTS["recent"])).skip(skip).limit(limit).to_list()
    return RecipeList(items=[to_summary(r) for r in items], total=total, skip=skip, limit=limit)


async def tag_counts(user: User) -> list[TagCount]:
    rows = await Recipe.find(Recipe.family_id == user.family_id).aggregate(
        [
            {"$unwind": "$tags"},
            {"$group": {"_id": "$tags", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
        ]
    ).to_list()
    return [TagCount(tag=r["_id"], count=r["count"]) for r in rows]


# --- writes -----------------------------------------------------------------


async def create(
    user: User,
    data: RecipeCreate,
    source: Optional[RecipeSource] = None,
    needs_review: bool = False,
) -> Recipe:
    source = source or RecipeSource(kind="manual")
    if data.source_url and not source.url:
        source.url = data.source_url
    source.site = site_of(source.url)

    total = data.total_minutes
    if total is None and (data.prep_minutes or data.cook_minutes):
        total = (data.prep_minutes or 0) + (data.cook_minutes or 0)

    recipe = Recipe(
        family_id=user.family_id,
        title=data.title.strip(),
        description=(data.description or "").strip() or None,
        ingredients=clean_ingredients(data.ingredients),
        steps=clean_steps(data.steps),
        prep_minutes=data.prep_minutes,
        cook_minutes=data.cook_minutes,
        total_minutes=total,
        servings=(data.servings or "").strip() or None,
        tags=clean_tags(data.tags),
        cuisine=(data.cuisine or "").strip() or None,
        notes=(data.notes or "").strip() or None,
        source=source,
        favorite=data.favorite,
        rating=data.rating,
        needs_review=needs_review,
    )
    await recipe.insert()
    return recipe


async def update(user: User, recipe_id: str, data: RecipeUpdate) -> Recipe:
    recipe = await get_owned(user, recipe_id)
    changes = data.model_dump(exclude_unset=True)

    if "title" in changes and changes["title"] is not None:
        recipe.title = changes["title"].strip()
    for field in ("description", "servings", "cuisine", "notes"):
        if field in changes:
            value = (changes[field] or "").strip()
            setattr(recipe, field, value or None)
    times_changed = any(f in changes and changes[f] != getattr(recipe, f) for f in ("prep_minutes", "cook_minutes"))
    for field in ("prep_minutes", "cook_minutes", "total_minutes", "rating"):
        if field in changes:
            setattr(recipe, field, changes[field])
    if times_changed and "total_minutes" not in changes:
        # The total follows prep + cook when the person changes those (an imported total is left alone otherwise).
        parts = (recipe.prep_minutes or 0) + (recipe.cook_minutes or 0)
        recipe.total_minutes = parts or None
    for field in ("favorite", "needs_review"):
        if field in changes and changes[field] is not None:
            setattr(recipe, field, changes[field])
    if data.ingredients is not None:
        recipe.ingredients = clean_ingredients(data.ingredients)
    if data.steps is not None:
        recipe.steps = clean_steps(data.steps)
    if data.tags is not None:
        recipe.tags = clean_tags(data.tags)
    if data.photo_ids is not None:
        await _set_photos(user, recipe, data.photo_ids)

    recipe.updated_at = datetime.now(timezone.utc)
    await recipe.save()
    return recipe


async def _set_photos(user: User, recipe: Recipe, photo_ids: list[str]) -> None:
    """Reorder or drop photos. Only photos already on this recipe may be listed."""
    unknown = [p for p in photo_ids if p not in recipe.photo_ids]
    if unknown:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail="photo_ids may only reorder or remove the recipe's own photos")
    removed = [p for p in recipe.photo_ids if p not in photo_ids]
    recipe.photo_ids = list(dict.fromkeys(photo_ids))
    for photo_id in removed:
        photo = await get_owned_photo(user, photo_id)
        if photo:
            await delete_photo(photo)


async def get_owned_photo(user: User, photo_id: str) -> Optional[Photo]:
    try:
        photo = await Photo.get(PydanticObjectId(photo_id))
    except Exception:
        return None
    if photo is None or photo.family_id != user.family_id:
        return None
    return photo


async def delete(user: User, recipe_id: str) -> None:
    recipe = await get_owned(user, recipe_id)
    for photo_id in recipe.photo_ids:
        photo = await get_owned_photo(user, photo_id)
        if photo:
            await delete_photo(photo)
    await recipe.delete()
