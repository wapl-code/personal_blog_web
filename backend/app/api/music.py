from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from fastapi.responses import PlainTextResponse, RedirectResponse

from app.api.deps import get_current_user, get_settings
from app.core.config import Settings
from app.core.errors import api_error
from app.db.session import SessionDep
from app.schemas.music import MusicPlaylistResponse
from app.services.music import (
    FAILURE_CACHE_SECONDS,
    MusicFetchFailed,
    MusicRateLimited,
    MusicTrackNotFound,
    fetch_music_playlist,
    get_track_audio,
    get_track_lyric,
)

router = APIRouter(
    prefix="/music",
    tags=["音乐"],
    dependencies=[Depends(get_current_user)],
)

SettingsDep = Annotated[Settings, Depends(get_settings)]
TrackId = Annotated[str, Path(pattern=r"^[0-9]{1,20}$")]


@contextmanager
def _readable_errors() -> Iterator[None]:
    try:
        yield
    except MusicTrackNotFound as exc:
        raise api_error(404, "MUSIC_TRACK_UNAVAILABLE", "这首歌暂时没有可用的音源") from exc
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


# 外部接口可能很慢，以下接口都先归还数据库连接再请求。


@router.get("", response_model=MusicPlaylistResponse)
def get_music(session: SessionDep, settings: SettingsDep) -> MusicPlaylistResponse:
    session.close()
    with _readable_errors():
        return MusicPlaylistResponse(tracks=fetch_music_playlist(settings))


@router.get("/tracks/{track_id}/audio", status_code=302, response_class=RedirectResponse)
def get_audio(track_id: TrackId, session: SessionDep, settings: SettingsDep) -> RedirectResponse:
    """跳转到临时播放地址：音频由浏览器直接下载，不经过本站服务器。"""
    session.close()
    with _readable_errors():
        url = get_track_audio(settings, track_id)
    # 地址会过期，不能让浏览器记住。
    return RedirectResponse(url, status_code=302, headers={"Cache-Control": "no-store"})


@router.get("/tracks/{track_id}/lyric", response_class=PlainTextResponse)
def get_lyric(track_id: TrackId, session: SessionDep, settings: SettingsDep) -> PlainTextResponse:
    session.close()
    with _readable_errors():
        text = get_track_lyric(settings, track_id)
    return PlainTextResponse(text, headers={"Cache-Control": "private, max-age=3600"})
