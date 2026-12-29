from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from api.schemas.orm.trip import ItemKind, TripItem


class TripInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    travelers: Optional[str] = None
    budget: Optional[float] = Field(default=None, ge=0)
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _order(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("The trip ends before it starts.")
        return self


class TripResponse(TripInput):
    id: str
    items: list[TripItem]
    spent: float  # cost of the items marked done


class TripItemInput(BaseModel):
    kind: ItemKind
    title: str = Field(min_length=1, max_length=300)
    detail: Optional[str] = None
    cost: Optional[float] = Field(default=None, ge=0)
    done: bool = False


class TripItemUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=300)
    detail: Optional[str] = None
    cost: Optional[float] = Field(default=None, ge=0)
    done: Optional[bool] = None
