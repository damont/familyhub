from fastapi import APIRouter, Depends

from api.schemas.dto.trip import TripInput, TripItemInput, TripItemUpdate, TripResponse
from api.schemas.orm.user import User
from api.services import trips as service
from api.utils.auth import get_current_user

router = APIRouter()


@router.get("", response_model=list[TripResponse])
async def list_trips(user: User = Depends(get_current_user)):
    return await service.list_trips(user)


@router.post("", response_model=TripResponse, status_code=201)
async def create_trip(data: TripInput, user: User = Depends(get_current_user)):
    return await service.create(user, data)


@router.get("/{trip_id}", response_model=TripResponse)
async def get_trip(trip_id: str, user: User = Depends(get_current_user)):
    return service.to_response(await service.get_owned(user, trip_id))


@router.put("/{trip_id}", response_model=TripResponse)
async def update_trip(trip_id: str, data: TripInput, user: User = Depends(get_current_user)):
    return await service.update(user, trip_id, data)


@router.delete("/{trip_id}", status_code=204)
async def delete_trip(trip_id: str, user: User = Depends(get_current_user)):
    await service.delete(user, trip_id)


@router.post("/{trip_id}/items", response_model=TripResponse, status_code=201)
async def add_item(trip_id: str, data: TripItemInput, user: User = Depends(get_current_user)):
    """Add a booking, idea, to-do or packing item."""
    return await service.add_item(user, trip_id, data)


@router.put("/{trip_id}/items/{item_id}", response_model=TripResponse)
async def update_item(trip_id: str, item_id: str, data: TripItemUpdate, user: User = Depends(get_current_user)):
    return await service.update_item(user, trip_id, item_id, data)


@router.delete("/{trip_id}/items/{item_id}", response_model=TripResponse)
async def delete_item(trip_id: str, item_id: str, user: User = Depends(get_current_user)):
    return await service.delete_item(user, trip_id, item_id)
