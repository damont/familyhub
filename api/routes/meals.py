from datetime import date

from fastapi import APIRouter, Depends

from api.schemas.dto.meal import (
    BuildListRequest,
    MealInput,
    MealResponse,
    ShoppingItemInput,
    ShoppingItemResponse,
    ShoppingItemUpdate,
)
from api.schemas.orm.user import User
from api.services import meals as service
from api.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=list[MealResponse])
async def list_meals(start: date, end: date, user: User = Depends(get_current_user)):
    """Planned dinners between two dates."""
    return await service.list_meals(user, start, end)


@router.get("/shopping", response_model=list[ShoppingItemResponse])
async def shopping_list(user: User = Depends(get_current_user)):
    return [service.item_response(i) for i in await service.shopping_list(user)]


@router.post("/shopping", response_model=ShoppingItemResponse, status_code=201)
async def add_item(data: ShoppingItemInput, user: User = Depends(get_current_user)):
    return service.item_response(await service.add_item(user, data.text))


@router.post("/shopping/build", response_model=list[ShoppingItemResponse])
async def build_list(data: BuildListRequest, user: User = Depends(get_current_user)):
    """Add ingredients from the recipes planned between two dates."""
    return [service.item_response(i) for i in await service.build_list(user, data.start, data.end)]


@router.delete("/shopping/checked", status_code=204)
async def clear_checked(user: User = Depends(get_current_user)):
    await service.clear_checked(user)


@router.put("/shopping/{item_id}", response_model=ShoppingItemResponse)
async def update_item(item_id: str, data: ShoppingItemUpdate, user: User = Depends(get_current_user)):
    return service.item_response(await service.update_item(user, item_id, data))


@router.delete("/shopping/{item_id}", status_code=204)
async def delete_item(item_id: str, user: User = Depends(get_current_user)):
    await service.delete_item(user, item_id)


@router.put("/{day}", response_model=MealResponse)
async def set_meal(day: date, data: MealInput, user: User = Depends(get_current_user)):
    """Set the dinner for a day, replacing any that was there."""
    return await service.set_meal(user, day, data)


@router.delete("/{day}", status_code=204)
async def clear_meal(day: date, user: User = Depends(get_current_user)):
    await service.clear_meal(user, day)
