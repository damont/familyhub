from datetime import date, datetime, timezone

from beanie import PydanticObjectId
from fastapi import HTTPException

from api.schemas.dto.meal import MealInput, MealResponse, ShoppingItemResponse, ShoppingItemUpdate
from api.schemas.orm.meal import Meal, ShoppingItem
from api.schemas.orm.user import User
from api.services import recipes as recipe_service


def _meal(m: Meal) -> MealResponse:
    return MealResponse(date=date.fromisoformat(m.date), title=m.title, recipe_id=m.recipe_id, note=m.note)


def item_response(i: ShoppingItem) -> ShoppingItemResponse:
    return ShoppingItemResponse(id=str(i.id), text=i.text, checked=i.checked, recipe_id=i.recipe_id)


async def _range(user: User, start: date, end: date) -> list[Meal]:
    return await Meal.find(
        {"family_id": user.family_id, "date": {"$gte": start.isoformat(), "$lte": end.isoformat()}}
    ).sort([("date", 1)]).to_list()


async def list_meals(user: User, start: date, end: date) -> list[MealResponse]:
    return [_meal(m) for m in await _range(user, start, end)]


async def set_meal(user: User, day: date, data: MealInput) -> MealResponse:
    title = (data.title or "").strip()
    if data.recipe_id:
        recipe = await recipe_service.get_owned(user, data.recipe_id)
        title = title or recipe.title
    if not title:
        raise HTTPException(status_code=422, detail="Give the meal a title or a recipe.")
    meal = await Meal.find_one(Meal.family_id == user.family_id, Meal.date == day.isoformat())
    meal = meal or Meal(family_id=user.family_id, date=day.isoformat(), title=title)
    meal.title, meal.recipe_id, meal.note = title, data.recipe_id, data.note
    meal.updated_at = datetime.now(timezone.utc)
    await meal.save()
    return _meal(meal)


async def clear_meal(user: User, day: date) -> None:
    await Meal.find(Meal.family_id == user.family_id, Meal.date == day.isoformat()).delete()


async def shopping_list(user: User) -> list[ShoppingItem]:
    return await ShoppingItem.find(ShoppingItem.family_id == user.family_id).sort([("created_at", 1)]).to_list()


async def add_item(user: User, text: str) -> ShoppingItem:
    item = ShoppingItem(family_id=user.family_id, text=text.strip())
    await item.insert()
    return item


async def _owned_item(user: User, item_id: str) -> ShoppingItem:
    item = await ShoppingItem.get(item_id) if PydanticObjectId.is_valid(item_id) else None
    if item is None or item.family_id != user.family_id:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


async def update_item(user: User, item_id: str, data: ShoppingItemUpdate) -> ShoppingItem:
    item = await _owned_item(user, item_id)
    for key, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(item, key, value)
    await item.save()
    return item


async def delete_item(user: User, item_id: str) -> None:
    await (await _owned_item(user, item_id)).delete()


async def clear_checked(user: User) -> None:
    await ShoppingItem.find(ShoppingItem.family_id == user.family_id, ShoppingItem.checked == True).delete()  # noqa: E712


async def build_list(user: User, start: date, end: date) -> list[ShoppingItem]:
    """Add the ingredients of the planned recipes. Lines already waiting on the list are not repeated."""
    have = {i.text.lower() for i in await shopping_list(user) if not i.checked}
    for meal in await _range(user, start, end):
        if not meal.recipe_id:
            continue
        try:
            recipe = await recipe_service.get_owned(user, meal.recipe_id)
        except HTTPException:
            continue  # the recipe was deleted
        for ingredient in recipe.ingredients:
            line = ingredient.raw.strip()
            if line and line.lower() not in have:
                have.add(line.lower())
                await ShoppingItem(family_id=user.family_id, text=line, recipe_id=meal.recipe_id).insert()
    return await shopping_list(user)
