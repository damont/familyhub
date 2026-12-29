from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class MealInput(BaseModel):
    recipe_id: Optional[str] = None
    title: Optional[str] = Field(default=None, max_length=200, description="Needed when there is no recipe.")
    note: Optional[str] = None


class MealResponse(BaseModel):
    date: date
    title: str
    recipe_id: Optional[str]
    note: Optional[str]


class ShoppingItemInput(BaseModel):
    text: str = Field(min_length=1, max_length=300)


class ShoppingItemUpdate(BaseModel):
    text: Optional[str] = Field(default=None, min_length=1, max_length=300)
    checked: Optional[bool] = None


class ShoppingItemResponse(BaseModel):
    id: str
    text: str
    checked: bool
    recipe_id: Optional[str]


class BuildListRequest(BaseModel):
    start: date
    end: date
