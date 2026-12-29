import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app.api.deps import get_optional_user, get_settings
from app.api.params import DbId
from app.core.config import Settings
from app.core.errors import api_error
from app.db.session import SessionDep
from app.models import User
from app.services.media import (
    MediaNotFound,
    ThumbnailUnavailable,
    get_media,
    media_file_path,
    media_thumbnail_path,
)
from app.services.media_refs import is_media_public
from app.services.reading import open_sections

logger = logging.getLogger(__name__)

# 未登录访客只短期缓存，关闭公开阅读或撤下文章后能较快失效；
# 始终是 private，防止代理或 CDN 保留副本。
_READER_MAX_AGE = 2592000
_ANONYMOUS_MAX_AGE = 3600
_FALLBACK_MAX_AGE = 300

router = APIRouter(prefix="/media", tags=["媒体"])


@router.get("/{media_id}")
def get_media_file(
    media_id: DbId,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
    user: Annotated[User | None, Depends(get_optional_user)],
    w: Annotated[int | None, Query(ge=64, le=2400)] = None,
) -> FileResponse:
    if user is None:
        sections = open_sections(session)
        if not sections:
            raise api_error(401, "AUTH_REQUIRED", "请先登录")
        if not is_media_public(session, media_id, sections):
            # 与图片不存在时完全相同，避免按编号试探。
            raise api_error(404, "MEDIA_NOT_FOUND", "图片不存在")
    media = get_media(session, media_id)
    if media is None:
        raise api_error(404, "MEDIA_NOT_FOUND", "图片不存在")
    # 生成缩略图可能较慢，先归还数据库连接。
    session.close()

    try:
        path = media_file_path(settings, media)
    except MediaNotFound as exc:
        raise api_error(404, "MEDIA_NOT_FOUND", "图片不存在") from exc
    if not path.is_file():
        raise api_error(404, "MEDIA_NOT_FOUND", "图片不存在")

    content_type = media.content_type
    max_age = _READER_MAX_AGE if user is not None else _ANONYMOUS_MAX_AGE
    if w is not None and content_type != "image/gif":
        try:
            variant = media_thumbnail_path(settings, media, w)
        except ThumbnailUnavailable as exc:
            logger.warning("生成缩略图失败：media=%s width=%s（%s）", media_id, w, exc)
            max_age = _FALLBACK_MAX_AGE
        else:
            if variant is not None:
                path, content_type = variant, "image/webp"
    return FileResponse(
        path,
        media_type=content_type,
        headers={"Cache-Control": f"private, max-age={max_age}"},
    )
