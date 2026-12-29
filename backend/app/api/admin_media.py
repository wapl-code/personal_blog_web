from typing import Annotated

from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_current_admin, get_settings, verify_request_source
from app.api.params import DbId, PageParam, PageSizeParam
from app.core.config import Settings
from app.core.errors import api_error
from app.db.session import SessionDep
from app.schemas.media import MediaListResponse, MediaSummary
from app.services.images import MAX_IMAGE_PIXELS, ImageInvalid, ImageTooLarge
from app.services.media import (
    MediaInUse,
    MediaNotFound,
    MediaTooLarge,
    create_media,
    delete_media,
    list_media,
    to_media_summary,
)
from app.services.media_refs import describe_usages

router = APIRouter(
    prefix="/admin/media",
    tags=["媒体管理"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=MediaListResponse)
def get_admin_media(
    session: SessionDep,
    page: PageParam = 1,
    page_size: PageSizeParam = 24,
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
def upload_admin_media(
    file: Annotated[UploadFile, File(...)],
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> MediaSummary:
    data = file.file.read(settings.max_upload_bytes + 1)
    # 处理大图可能较慢，先归还数据库连接。
    session.close()
    try:
        media = create_media(session, settings, file.filename, data)
    except MediaTooLarge as exc:
        raise api_error(413, "MEDIA_TOO_LARGE", "图片过大，请压缩后重试") from exc
    except ImageTooLarge as exc:
        raise api_error(
            413,
            "MEDIA_TOO_LARGE",
            f"图片像素过多（最多 {MAX_IMAGE_PIXELS // 10_000} 万像素），请缩小后重试",
        ) from exc
    except ImageInvalid as exc:
        raise api_error(
            415, "MEDIA_TYPE_INVALID", "只支持能正常打开的 JPG、PNG、WebP、GIF 图片"
        ) from exc
    except IntegrityError as exc:
        raise api_error(409, "MEDIA_CONFLICT", "图片保存冲突，请重试") from exc
    return to_media_summary(media)


@router.delete("/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_media(
    media_id: DbId,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    try:
        delete_media(session, settings, media_id)
    except MediaNotFound as exc:
        raise api_error(404, "MEDIA_NOT_FOUND", "图片不存在") from exc
    except MediaInUse as exc:
        places = describe_usages(exc.usages) or "站点内容"
        raise api_error(
            409, "MEDIA_IN_USE", f"图片正在使用：{places}。请先移除引用再删除"
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
