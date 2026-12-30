import json
import logging
import threading
import time
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlparse

import httpx

from app.core.config import Settings
from app.schemas.music import MusicTrack

logger = logging.getLogger(__name__)

# 上游失败后先等一会儿再重试，避免每个访客都重新等待一次超时。
FAILURE_CACHE_SECONDS = 30
# 没有旧歌单可用时才需要等待；限制人数，避免占满处理请求的线程。
_MAX_WAITERS = 8
_MAX_RESPONSE_BYTES = 5 * 1024 * 1024


class MusicFetchFailed(Exception):
    pass


class MusicRateLimited(Exception):
    pass


@dataclass
class _Playlist:
    """一个歌单的最近结果；字段由 lock 保护，refreshing 保证同时只有一次请求。"""

    lock: threading.Lock = field(default_factory=threading.Lock)
    refreshing: threading.Lock = field(default_factory=threading.Lock)
    waiters: threading.Semaphore = field(
        default_factory=lambda: threading.Semaphore(_MAX_WAITERS)
    )
    tracks: list[MusicTrack] | None = None
    stored_at: float = 0.0
    error: MusicFetchFailed | MusicRateLimited | None = None
    failed_at: float = 0.0


_cache: dict[tuple[str, str], _Playlist] = {}
_cache_lock = threading.Lock()


def clear_music_cache() -> None:
    with _cache_lock:
        _cache.clear()


def _playlist(settings: Settings) -> _Playlist:
    key = (settings.music_api_base_url, settings.music_playlist_id)
    with _cache_lock:
        return _cache.setdefault(key, _Playlist())


def _copy(tracks: list[MusicTrack]) -> list[MusicTrack]:
    return [track.model_copy() for track in tracks]


def _settled(
    playlist: _Playlist, settings: Settings, started: float
) -> list[MusicTrack] | None:
    """无需请求上游时返回歌单或抛出最近的错误；需要刷新时返回 None。"""
    now = time.monotonic()
    with playlist.lock:
        tracks = playlist.tracks
        if tracks is not None and (
            now - playlist.stored_at < settings.music_cache_seconds
            # 等待期间别的请求刚取回的结果，即使关闭缓存也可以直接用。
            or playlist.stored_at > started
        ):
            return _copy(tracks)
        if playlist.error is None or now - playlist.failed_at >= FAILURE_CACHE_SECONDS:
            return None
        error = playlist.error
    if tracks is not None:
        return _copy(tracks)
    # 每次抛出新的异常，避免多个线程共用同一个对象的调用栈。
    raise type(error)(*error.args)


def fetch_music_playlist(settings: Settings) -> list[MusicTrack]:
    """读取歌单：同时只请求一次上游，失败时优先返回上次成功的结果。"""
    started = time.monotonic()
    playlist = _playlist(settings)
    settled = _settled(playlist, settings, started)
    if settled is not None:
        return settled

    if not playlist.refreshing.acquire(blocking=False):
        # 其他请求正在刷新。
        with playlist.lock:
            if playlist.tracks is not None:
                return _copy(playlist.tracks)
        _wait_for_refresh(playlist, settings)
    try:
        settled = _settled(playlist, settings, started)
        return settled if settled is not None else _refresh(playlist, settings)
    finally:
        playlist.refreshing.release()


def _wait_for_refresh(playlist: _Playlist, settings: Settings) -> None:
    """等到正在进行的刷新结束，并取得刷新权。"""
    if not playlist.waiters.acquire(blocking=False):
        raise MusicFetchFailed("音乐歌单正在加载，请稍后再试")
    try:
        if not playlist.refreshing.acquire(
            timeout=settings.music_fetch_timeout_seconds + 1
        ):
            raise MusicFetchFailed("音乐接口请求超时，请稍后再试")
    finally:
        playlist.waiters.release()


def _refresh(playlist: _Playlist, settings: Settings) -> list[MusicTrack]:
    try:
        tracks = _normalize_tracks(_fetch_payload(settings), settings.music_video_map)
    except (MusicFetchFailed, MusicRateLimited) as exc:
        error = exc
    except Exception:
        logger.exception("处理音乐歌单时出现异常")
        error = MusicFetchFailed("音乐接口返回的数据格式不正确")
    else:
        with playlist.lock:
            playlist.tracks = _copy(tracks)
            playlist.stored_at = time.monotonic()
            playlist.error = None
        return tracks

    with playlist.lock:
        playlist.error = type(error)(*error.args)
        playlist.failed_at = time.monotonic()
        previous = playlist.tracks
    if previous is None:
        raise error
    logger.warning("音乐歌单刷新失败，继续使用上次的结果")
    return _copy(previous)


def _to_https(value: object) -> str:
    url = str(value or "").strip()
    if url.startswith("http://"):
        return "https://" + url[7:]
    return url


def _track_id(value: object) -> str:
    if value is None:
        return ""
    url = str(value)
    try:
        return (parse_qs(urlparse(url).query).get("id") or [""])[0]
    except ValueError:
        return str(value)


def _normalize_artist(value: object) -> str:
    if isinstance(value, list):
        return ", ".join(str(item) for item in value if item)
    return str(value or "").strip()


def _normalize_tracks(
    payload: object, videos: dict[str, str] | None = None
) -> list[MusicTrack]:
    if isinstance(payload, dict):
        error = payload.get("error")
        if error:
            logger.warning("外部音乐歌单不可用：%.200r", error)
            raise MusicFetchFailed("音乐歌单不存在或暂时无法读取")
        raise MusicFetchFailed("音乐接口返回的数据格式不正确")
    if not isinstance(payload, list):
        raise MusicFetchFailed("音乐接口返回的数据格式不正确")

    tracks: list[MusicTrack] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            continue
        audio_url = _to_https(item.get("url") or item.get("src"))
        lyric_url = _to_https(item.get("lrc") or item.get("lyric"))
        cover_url = _to_https(item.get("pic") or item.get("cover"))
        raw_id = _track_id(audio_url) or _track_id(lyric_url)
        track_id = str(item.get("id") or raw_id or f"track-{index + 1}")
        video_id = (videos or {}).get(track_id, "")
        if track_id in seen_ids:
            track_id = f"{track_id}-{index + 1}"
        seen_ids.add(track_id)
        title = str(item.get("name") or item.get("title") or "").strip()
        artist = _normalize_artist(item.get("artist") or item.get("author"))
        tracks.append(
            MusicTrack(
                id=track_id,
                title=title or "未知歌曲",
                artist=artist or "未知歌手",
                cover_url=cover_url,
                audio_url=audio_url,
                lyric_url=lyric_url,
                video_id=video_id,
            )
        )
    return tracks


def _create_client(settings: Settings) -> httpx.Client:
    return httpx.Client(
        timeout=settings.music_fetch_timeout_seconds,
        follow_redirects=True,
        headers={"User-Agent": "wapl-blog/1.0"},
    )


def _fetch_payload(settings: Settings) -> object:
    params = {
        "server": "netease",
        "type": "playlist",
        "id": settings.music_playlist_id,
    }
    # httpx 的超时只针对单次读写，这里再限制总时长，防止上游一点点地返回数据。
    deadline = time.monotonic() + settings.music_fetch_timeout_seconds
    body = bytearray()
    try:
        with (
            _create_client(settings) as client,
            client.stream("GET", settings.music_api_base_url, params=params) as response,
        ):
            if response.status_code == 429:
                raise MusicRateLimited()
            if response.status_code >= 400:
                logger.warning("外部音乐接口返回状态码 %s", response.status_code)
                raise MusicFetchFailed("音乐接口返回异常，请稍后再试")
            for chunk in response.iter_bytes():
                body += chunk
                if len(body) > _MAX_RESPONSE_BYTES:
                    raise MusicFetchFailed("音乐接口返回的数据过大")
                if time.monotonic() > deadline:
                    raise MusicFetchFailed("音乐接口请求超时，请稍后再试")
    except httpx.TimeoutException as exc:
        raise MusicFetchFailed("音乐接口请求超时，请稍后再试") from exc
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        logger.warning("请求外部音乐接口失败：%s", type(exc).__name__)
        raise MusicFetchFailed("无法连接音乐接口，请稍后再试") from exc

    try:
        return json.loads(bytes(body))
    except ValueError as exc:
        raise MusicFetchFailed("音乐接口返回了无法解析的数据") from exc
