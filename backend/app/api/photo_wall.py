from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_session
from app.schemas.photo_wall import PhotoWallListResponse
from app.services.photo_wall import list_photo_wall, to_photo_wall_summary

router = APIRouter(
    prefix="/photo-wall",
    tags=["照片墙"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=PhotoWallListResponse)
def get_photo_wall(
    session: Annotated[Session, Depends(get_session)],
) -> PhotoWallListResponse:
    return PhotoWallListResponse(
        items=[to_photo_wall_summary(item) for item in list_photo_wall(session)]
    )
