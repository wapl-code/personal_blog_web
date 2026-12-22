import logging
import threading
import time
from urllib.parse import parse_qs, urlparse

import httpx

from app.core.config import Settings
from app.schemas.music import MusicTrack

logger = logging.getLogger(__name__)


class MusicFetchFailed(Exception):
    pass


class MusicRateLimited(Exception):
    pass


_cache: dict[tuple[str, str], tuple[float, list[MusicTrack]]] = {}
_cache_lock = threading.Lock()


def clear_music_cache() -> None:
    with _cache_lock:
        _cache.clear()


def _cache_key(settings: Settings) -> tuple[str, str]:
    return settings.music_api_base_url, settings.music_playlist_id


def _cached_tracks(
    settings: Settings, now: float
) -> list[MusicTrack] | None:
    with _cache_lock:
        cached = _cache.get(_cache_key(settings))
    if cached is None:
        return None
    stored_at, tracks = cached
    if settings.music_cache_seconds <= 0 or now - stored_at >= settings.music_cache_seconds:
        return None
    return [track.model_copy() for track in tracks]


def _store_cache(settings: Settings, tracks: list[MusicTrack], now: float) -> None:
    with _cache_lock:
        _cache[_cache_key(settings)] = (now, [track.model_copy() for track in tracks])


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


def _normalize_tracks(payload: object) -> list[MusicTrack]:
    if isinstance(payload, dict):
        error = payload.get("error")
        if error:
            logger.warning("外部音乐歌单不可用：%s", error)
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
            )
        )
    return tracks


def _fetch_payload(settings: Settings) -> object:
    params = {
        "server": "netease",
        "type": "playlist",
        "id": settings.music_playlist_id,
    }
    try:
        with httpx.Client(
            timeout=settings.music_fetch_timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": "wapl-blog/1.0"},
        ) as client:
            response = client.get(settings.music_api_base_url, params=params)
    except httpx.TimeoutException as exc:
        raise MusicFetchFailed("音乐接口请求超时，请稍后再试") from exc
    except httpx.HTTPError as exc:
        logger.warning("请求外部音乐接口失败：%s", type(exc).__name__)
        raise MusicFetchFailed("无法连接音乐接口，请稍后再试") from exc

    if response.status_code == 429:
        raise MusicRateLimited()
    if response.status_code >= 400:
        logger.warning("外部音乐接口返回状态码 %s", response.status_code)
        raise MusicFetchFailed("音乐接口返回异常，请稍后再试")
    try:
        return response.json()
    except ValueError as exc:
        raise MusicFetchFailed("音乐接口返回了无法解析的数据") from exc


def fetch_music_playlist(settings: Settings) -> list[MusicTrack]:
    now = time.monotonic()
    cached = _cached_tracks(settings, now)
    if cached is not None:
        return cached

    payload = _fetch_payload(settings)
    tracks = _normalize_tracks(payload)
    _store_cache(settings, tracks, time.monotonic())
    return tracks
