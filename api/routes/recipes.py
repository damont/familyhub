from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from api.schemas.dto.photo import PhotoResponse
from api.schemas.dto.recipe import (
    RecipeCreate,
    RecipeList,
    RecipeResponse,
    RecipeSort,
    RecipeUpdate,
    TagCount,
)
from api.schemas.orm.user import User
from api.services import recipes as service
from api.services.photos import PhotoError, save_photo
from api.utils.auth import get_current_user
from api.utils.dto import photo_to_response

router = APIRouter()


@router.get("", response_model=RecipeList)
async def search_recipes(
    q: Optional[str] = Query(None, description="Words to find in the title, tags, ingredients or notes. Every word must match."),
    tag: Optional[str] = None,
    ingredient: Optional[str] = Query(None, description="Comma-separated; a recipe must contain all of them."),
    favorite: Optional[bool] = None,
    needs_review: Optional[bool] = None,
    max_minutes: Optional[int] = Query(None, ge=0),
    sort: RecipeSort = "recent",
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(get_current_user),
):
    return await service.search(user, q, tag, ingredient, favorite, needs_review, max_minutes, sort, skip, limit)


@router.get("/tags", response_model=list[TagCount])
async def list_tags(user: User = Depends(get_current_user)):
    return await service.tag_counts(user)


@router.post("", response_model=RecipeResponse, status_code=status.HTTP_201_CREATED)
async def create_recipe(data: RecipeCreate, user: User = Depends(get_current_user)):
    """Create a recipe. Ingredients may be just `{"raw": "2 cups flour"}`; the API splits out quantity, unit and name."""
    return service.to_response(await service.create(user, data))


@router.get("/{recipe_id}", response_model=RecipeResponse)
async def get_recipe(recipe_id: str, user: User = Depends(get_current_user)):
    return service.to_response(await service.get_owned(user, recipe_id))


@router.put("/{recipe_id}", response_model=RecipeResponse)
async def update_recipe(recipe_id: str, data: RecipeUpdate, user: User = Depends(get_current_user)):
    return service.to_response(await service.update(user, recipe_id, data))


@router.delete("/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_recipe(recipe_id: str, user: User = Depends(get_current_user)):
    await service.delete(user, recipe_id)


@router.post("/{recipe_id}/photos", response_model=PhotoResponse, status_code=status.HTTP_201_CREATED)
async def add_photo(recipe_id: str, file: UploadFile = File(...), user: User = Depends(get_current_user)):
    """Attach a picture. The first picture on a recipe is its cover."""
    recipe = await service.get_owned(user, recipe_id)
    try:
        photo = await save_photo(user, await file.read(), filename=file.filename, recipe_id=str(recipe.id))
    except PhotoError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    recipe.photo_ids.append(str(photo.id))
    await recipe.save()
    return photo_to_response(photo)
