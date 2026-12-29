from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_settings
from app.core.config import Settings
from app.core.errors import api_error
from app.db.session import SessionDep
from app.schemas.music import MusicPlaylistResponse
from app.services.music import (
    FAILURE_CACHE_SECONDS,
    MusicFetchFailed,
    MusicRateLimited,
    fetch_music_playlist,
)

router = APIRouter(
    prefix="/music",
    tags=["音乐"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=MusicPlaylistResponse)
def get_music(
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> MusicPlaylistResponse:
    # 外部接口可能很慢，等待期间不占用数据库连接。
    session.close()
    try:
        tracks = fetch_music_playlist(settings)
    except MusicRateLimited as exc:
        raise api_error(
            429,
            "MUSIC_RATE_LIMITED",
            f"外部音乐接口请求过于频繁，请 {FAILURE_CACHE_SECONDS} 秒后再试",
            {"Retry-After": str(FAILURE_CACHE_SECONDS)},
        ) from exc
    except MusicFetchFailed as exc:
        raise api_error(
            502,
            "MUSIC_FETCH_FAILED",
            str(exc) or "音乐歌单获取失败，请稍后再试",
        ) from exc
    return MusicPlaylistResponse(tracks=tracks)
