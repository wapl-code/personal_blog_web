from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, verify_request_source
from app.core.errors import api_error
from app.db.session import get_session
from app.schemas.photo_wall import PhotoWallListResponse, PhotoWallUpdate
from app.services.photo_wall import (
    PhotoWallLimitExceeded,
    PhotoWallMediaNotFound,
    PhotoWallOrderInvalid,
    list_photo_wall,
    replace_photo_wall,
    to_photo_wall_summary,
)

router = APIRouter(
    prefix="/admin/photo-wall",
    tags=["照片墙管理"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=PhotoWallListResponse)
def get_admin_photo_wall(
    session: Annotated[Session, Depends(get_session)],
) -> PhotoWallListResponse:
    return PhotoWallListResponse(
        items=[to_photo_wall_summary(item) for item in list_photo_wall(session)]
    )


@router.put("", response_model=PhotoWallListResponse)
def update_admin_photo_wall(
    payload: PhotoWallUpdate,
    session: Annotated[Session, Depends(get_session)],
) -> PhotoWallListResponse:
    try:
        items = replace_photo_wall(session, payload.media_ids)
    except PhotoWallLimitExceeded as exc:
        raise api_error(
            400, "PHOTO_WALL_LIMIT_EXCEEDED", "照片墙最多支持 36 张照片"
        ) from exc
    except PhotoWallOrderInvalid as exc:
        raise api_error(
            400, "PHOTO_WALL_ORDER_INVALID", "照片墙中有重复的图片"
        ) from exc
    except PhotoWallMediaNotFound as exc:
        raise api_error(
            404, "MEDIA_NOT_FOUND", "照片墙里有图片已经不存在，请重新选择"
        ) from exc
    return PhotoWallListResponse(
        items=[to_photo_wall_summary(item) for item in items]
    )
