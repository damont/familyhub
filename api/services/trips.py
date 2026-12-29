from datetime import datetime, timezone
from uuid import uuid4

from beanie import PydanticObjectId
from fastapi import HTTPException

from api.schemas.dto.trip import TripInput, TripItemInput, TripItemUpdate, TripResponse
from api.schemas.orm.trip import Trip, TripItem
from api.schemas.orm.user import User


def to_response(trip: Trip) -> TripResponse:
    return TripResponse(
        id=str(trip.id),
        spent=sum(i.cost or 0 for i in trip.items if i.done),
        **trip.model_dump(exclude={"id", "family_id", "created_at", "updated_at"}),
    )


async def get_owned(user: User, trip_id: str) -> Trip:
    trip = await Trip.get(trip_id) if PydanticObjectId.is_valid(trip_id) else None
    if trip is None or trip.family_id != user.family_id:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip


async def list_trips(user: User) -> list[TripResponse]:
    trips = await Trip.find(Trip.family_id == user.family_id).sort([("start_date", 1)]).to_list()
    return [to_response(t) for t in trips]


async def create(user: User, data: TripInput) -> TripResponse:
    trip = Trip(family_id=user.family_id, **data.model_dump(mode="json"))
    await trip.insert()
    return to_response(trip)


async def _save(trip: Trip) -> TripResponse:
    trip.updated_at = datetime.now(timezone.utc)
    await trip.save()
    return to_response(trip)


async def update(user: User, trip_id: str, data: TripInput) -> TripResponse:
    trip = await get_owned(user, trip_id)
    for key, value in data.model_dump(mode="json", exclude_unset=True).items():
        setattr(trip, key, value)
    return await _save(trip)


async def delete(user: User, trip_id: str) -> None:
    await (await get_owned(user, trip_id)).delete()


# Items change one at a time with atomic updates, so two people adding at once don't lose work.
async def add_item(user: User, trip_id: str, data: TripItemInput) -> TripResponse:
    trip = await get_owned(user, trip_id)
    item = TripItem(id=uuid4().hex[:12], **data.model_dump())
    await Trip.get_motor_collection().update_one({"_id": trip.id}, {"$push": {"items": item.model_dump()}})
    return to_response(await Trip.get(trip.id))


async def update_item(user: User, trip_id: str, item_id: str, data: TripItemUpdate) -> TripResponse:
    trip = await get_owned(user, trip_id)
    changes = {f"items.$.{k}": v for k, v in data.model_dump(exclude_unset=True).items()
               if not (k in ("title", "done") and v is None)}
    result = await Trip.get_motor_collection().update_one(
        {"_id": trip.id, "items.id": item_id}, {"$set": changes or {"updated_at": datetime.now(timezone.utc)}}
    )
    if result.matched_count != 1:
        raise HTTPException(status_code=404, detail="Item not found")
    return to_response(await Trip.get(trip.id))


async def delete_item(user: User, trip_id: str, item_id: str) -> TripResponse:
    trip = await get_owned(user, trip_id)
    await Trip.get_motor_collection().update_one({"_id": trip.id}, {"$pull": {"items": {"id": item_id}}})
    return to_response(await Trip.get(trip.id))
