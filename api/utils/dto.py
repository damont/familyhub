from api.schemas.dto.photo import PhotoResponse
from api.schemas.orm.photo import Photo


def photo_to_response(photo: Photo) -> PhotoResponse:
    return PhotoResponse(
        id=str(photo.id),
        recipe_id=photo.recipe_id,
        import_id=photo.import_id,
        content_type=photo.content_type,
        size=photo.size,
        filename=photo.filename,
        created_at=photo.created_at,
    )
