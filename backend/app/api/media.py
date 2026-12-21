from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_settings
from app.core.config import Settings
from app.core.errors import api_error
from app.db.session import get_session
from app.services.media import get_media, media_file_path

router = APIRouter(
    prefix="/media",
    tags=["媒体"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/{media_id}")
def get_media_file(
    media_id: int,
    session: Annotated[Session, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FileResponse:
    media = get_media(session, media_id)
    if media is None:
        raise api_error(404, "MEDIA_NOT_FOUND", "图片不存在")
    path = media_file_path(settings, media)
    if not path.is_file():
        raise api_error(404, "MEDIA_NOT_FOUND", "图片不存在")
    return FileResponse(
        path,
        media_type=media.content_type,
        headers={"Cache-Control": "private, max-age=3600"},
    )
