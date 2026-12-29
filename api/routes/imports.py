from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile, status

from api.schemas.dto.recipe import RecipeResponse
from api.schemas.dto.recipe_import import (
    ImportCompleteRequest,
    ImportFailRequest,
    ImportResponse,
    ImportUrlRequest,
)
from api.schemas.orm.recipe_import import ImportStatus
from api.schemas.orm.user import User
from api.services import imports as service
from api.services import recipes as recipe_service
from api.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=list[ImportResponse])
async def list_imports(
    status_filter: Optional[ImportStatus] = Query(None, alias="status", description="Agents ask for `queued`."),
    user: User = Depends(get_current_user),
):
    return [service.to_response(i) for i in await service.list_for(user, status_filter)]


@router.post("/url", response_model=ImportResponse, status_code=status.HTTP_201_CREATED)
async def import_from_url(data: ImportUrlRequest, user: User = Depends(get_current_user)):
    """Read a recipe from a web page. If the API can't read it, the import is queued for an agent."""
    return service.to_response(await service.import_url(user, data.url))


@router.post("/images", response_model=ImportResponse, status_code=status.HTTP_201_CREATED)
async def import_from_images(files: list[UploadFile] = File(...), user: User = Depends(get_current_user)):
    """Upload pictures of a recipe (a cookbook page, a recipe card).

    If the server has a vision model set up (LLM_API_KEY) the background worker reads them; poll the
    import for the result. Otherwise the import waits in the queue for an agent.
    """
    payload = [(f.filename, await f.read()) for f in files]
    return service.to_response(await service.queue_images(user, payload))


@router.get("/{import_id}", response_model=ImportResponse)
async def get_import(import_id: str, user: User = Depends(get_current_user)):
    return service.to_response(await service.get_owned(user, import_id))


@router.delete("/{import_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_import(import_id: str, user: User = Depends(get_current_user)):
    await service.delete(user, import_id)


@router.post("/{import_id}/retry", response_model=ImportResponse)
async def retry_import(import_id: str, user: User = Depends(get_current_user)):
    return service.to_response(await service.retry(user, import_id))


@router.post("/{import_id}/claim", response_model=ImportResponse)
async def claim_import(import_id: str, user: User = Depends(get_current_user)):
    """Agent: take a queued import (409 if someone else has it). Its pictures are at /api/photos/{id}."""
    return service.to_response(await service.claim(user, import_id))


@router.post("/{import_id}/complete", response_model=ImportResponse)
async def complete_import(import_id: str, data: ImportCompleteRequest, user: User = Depends(get_current_user)):
    """Agent: send the recipe you read. The import's pictures become the recipe's pictures."""
    return service.to_response(await service.complete(user, import_id, data.recipe))


@router.post("/{import_id}/fail", response_model=ImportResponse)
async def fail_import(import_id: str, data: ImportFailRequest, user: User = Depends(get_current_user)):
    """Agent: could not read it. The message is shown to the user."""
    return service.to_response(await service.fail(user, import_id, data.message))


@router.get("/{import_id}/recipe", response_model=RecipeResponse)
async def get_import_recipe(import_id: str, user: User = Depends(get_current_user)):
    item = await service.get_owned(user, import_id)
    return recipe_service.to_response(await recipe_service.get_owned(user, item.recipe_id or ""))
