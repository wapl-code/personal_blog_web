from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_settings, verify_request_source
from app.core.config import Settings
from app.core.errors import api_error
from app.db.session import get_session
from app.schemas.media import MediaListResponse, MediaSummary
from app.services.media import (
    MediaInUse,
    MediaNotFound,
    MediaTooLarge,
    MediaTypeInvalid,
    create_media,
    delete_media,
    list_media,
    to_media_summary,
)

router = APIRouter(
    prefix="/admin/media",
    tags=["媒体管理"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=MediaListResponse)
def get_admin_media(
    session: Annotated[Session, Depends(get_session)],
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=100),
) -> MediaListResponse:
    items, total = list_media(session, page, page_size)
    return MediaListResponse(
        items=[to_media_summary(media) for media in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=MediaSummary,
    status_code=status.HTTP_201_CREATED,
)
async def upload_admin_media(
    file: Annotated[UploadFile, File(...)],
    session: Annotated[Session, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> MediaSummary:
    data = await file.read(settings.max_upload_bytes + 1)
    await file.close()
    try:
        media = create_media(session, settings, file.filename, data)
    except MediaTooLarge as exc:
        raise api_error(413, "MEDIA_TOO_LARGE", "图片过大，请压缩后重试") from exc
    except MediaTypeInvalid as exc:
        raise api_error(
            415, "MEDIA_TYPE_INVALID", "只支持 JPG、PNG、WebP、GIF 图片"
        ) from exc
    except IntegrityError as exc:
        raise api_error(409, "MEDIA_CONFLICT", "图片保存冲突，请重试") from exc
    return to_media_summary(media)


@router.delete("/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_media(
    media_id: int,
    session: Annotated[Session, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    try:
        delete_media(session, settings, media_id)
    except MediaNotFound as exc:
        raise api_error(404, "MEDIA_NOT_FOUND", "图片不存在") from exc
    except MediaInUse as exc:
        raise api_error(409, "MEDIA_IN_USE", "这张图片正在被站点内容使用，请先移除相关引用") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
