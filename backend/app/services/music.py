"""音乐歌单、播放地址和歌词：依次使用内存缓存、网易云、备用接口和本地副本。"""

import logging
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

import httpx

from app.core.config import Settings
from app.schemas.music import MusicTrack
from app.services import music_sources as sources
from app.services import music_store as store
from app.services.music_sources import MusicFetchFailed, MusicRateLimited

__all__ = [
    "FAILURE_CACHE_SECONDS",
    "MusicFetchFailed",
    "MusicRateLimited",
    "MusicTrackNotFound",
    "clear_music_cache",
    "fetch_music_playlist",
    "get_track_audio",
    "get_track_lyric",
]

logger = logging.getLogger(__name__)

# 上游失败后先等一会儿再重试，避免每个访客都重新等待一次超时。
FAILURE_CACHE_SECONDS = 30
# 播放地址约 20 分钟失效，提前换新，保证拿到手的还能放完一首歌。
AUDIO_CACHE_SECONDS = 600
NO_AUDIO_CACHE_SECONDS = 300
# 备用接口提示次数用完后，这段时间内不再请求。
BACKUP_PAUSE_SECONDS = 1800
# 没有旧歌单可用时才需要等待；限制人数，避免占满处理请求的线程。
_MAX_WAITERS = 8
# 同时取播放地址和歌词的请求数。
_MAX_LOOKUPS = 6
_NETEASE_ID = re.compile(r"\d{1,20}", re.ASCII)


class MusicTrackNotFound(Exception):
    """歌曲不在歌单里，或者暂时没有可用的音源。"""


@dataclass
class _Playlist:
    """一个歌单的最近结果；字段由 lock 保护，refreshing 保证同时只有一次请求。"""

    lock: threading.Lock = field(default_factory=threading.Lock)
    refreshing: threading.Lock = field(default_factory=threading.Lock)
    waiters: threading.Semaphore = field(
        default_factory=lambda: threading.Semaphore(_MAX_WAITERS)
    )
    tracks: list[MusicTrack] | None = None
    stored_at: float = float("-inf")
    error: MusicFetchFailed | MusicRateLimited | None = None
    failed_at: float = 0.0


_cache: dict[tuple[str, ...], _Playlist] = {}
_cache_lock = threading.Lock()
# 歌曲 ID -> (播放地址, 过期时间)；空地址表示没有音源。
_audio: dict[str, tuple[str, float]] = {}
_lookups = threading.BoundedSemaphore(_MAX_LOOKUPS)
_backup_paused_until = float("-inf")


def clear_music_cache() -> None:
    global _backup_paused_until
    with _cache_lock:
        _cache.clear()
        _audio.clear()
        _backup_paused_until = float("-inf")


def _create_client(settings: Settings) -> httpx.Client:
    return sources.create_client(settings)


def _playlist(settings: Settings) -> _Playlist:
    key = (
        settings.music_netease_base_url,
        settings.music_api_base_url,
        settings.music_playlist_id,
        str(settings.upload_dir),
    )
    with _cache_lock:
        playlist = _cache.get(key)
        if playlist is None:
            # 重启后先用本地副本垫底，刷新失败时仍有歌单可用。
            playlist = _cache[key] = _Playlist(tracks=store.load_playlist(settings))
        return playlist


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
        # 直连和备用接口可能先后各等一次超时。
        if not playlist.refreshing.acquire(
            timeout=settings.music_fetch_timeout_seconds * 2 + 1
        ):
            raise MusicFetchFailed("音乐接口请求超时，请稍后再试")
    finally:
        playlist.waiters.release()


def _load_from_sources(settings: Settings) -> list[MusicTrack]:
    videos = settings.music_video_map
    with _create_client(settings) as client:
        try:
            return sources.netease_playlist(client, settings, videos)
        except (MusicFetchFailed, MusicRateLimited):
            if not settings.music_api_base_url:
                raise
            logger.warning("直连网易云失败，改用备用音乐接口")
        except (KeyError, TypeError, AttributeError, ValueError):
            if not settings.music_api_base_url:
                raise
            logger.exception("网易云返回的数据无法识别，改用备用音乐接口")
        return sources.backup_playlist(client, settings, videos)


def _with_local_urls(track: MusicTrack) -> MusicTrack:
    """播放和歌词改走站内地址，由后端挑选可用的来源。"""
    if not _NETEASE_ID.fullmatch(track.id):
        return track
    base = f"/api/music/tracks/{track.id}"
    return track.model_copy(
        update={
            "audio_url": f"{base}/audio" if track.audio_url else "",
            "lyric_url": f"{base}/lyric" if track.lyric_url else "",
        }
    )


def _keep_details(tracks: list[MusicTrack], known: list[MusicTrack] | None) -> list[MusicTrack]:
    """备用接口没有时长和会员标记，封面也不稳定；已有直连数据的歌曲沿用原来的。"""
    detailed = {track.id: track for track in known or [] if track.duration}
    return [track if track.duration else detailed.get(track.id, track) for track in tracks]


def _refresh(playlist: _Playlist, settings: Settings) -> list[MusicTrack]:
    try:
        tracks = [_with_local_urls(track) for track in _load_from_sources(settings)]
        tracks = _keep_details(tracks, playlist.tracks)
    except (MusicFetchFailed, MusicRateLimited) as exc:
        error = exc
    except Exception:
        logger.exception("处理音乐歌单时出现异常")
        error = MusicFetchFailed("音乐接口返回的数据格式不正确")
    else:
        with playlist.lock:
            changed = playlist.tracks != tracks
            playlist.tracks = _copy(tracks)
            playlist.stored_at = time.monotonic()
            playlist.error = None
        if changed and tracks:
            store.save_playlist(settings, tracks)
        return tracks

    with playlist.lock:
        playlist.error = type(error)(*error.args)
        playlist.failed_at = time.monotonic()
        previous = playlist.tracks
    if previous is None:
        raise error
    logger.warning("音乐歌单刷新失败，继续使用上次的结果")
    return _copy(previous)


def _require_track(settings: Settings, track_id: str) -> None:
    """只为歌单里的歌曲取地址，避免被当成通用的音乐代理。"""
    if not any(track.id == track_id for track in fetch_music_playlist(settings)):
        raise MusicTrackNotFound()


def _lookup(
    settings: Settings,
    track_id: str,
    direct: Callable[[httpx.Client, Settings, str], str],
    backup: Callable[[httpx.Client, Settings, str], str],
) -> str:
    """先直连，没有结果再用备用接口；两边都连不上时抛出错误。"""
    global _backup_paused_until
    if not _lookups.acquire(timeout=settings.music_fetch_timeout_seconds):
        raise MusicFetchFailed("音乐请求过多，请稍后再试")
    try:
        failure = None
        with _create_client(settings) as client:
            try:
                if found := direct(client, settings, track_id):
                    return found
            except (MusicFetchFailed, MusicRateLimited) as exc:
                failure = exc
            except (KeyError, TypeError, AttributeError, ValueError, IndexError):
                logger.exception("网易云返回的数据无法识别")
                failure = MusicFetchFailed("音乐接口返回的数据格式不正确")
            if settings.music_api_base_url and time.monotonic() >= _backup_paused_until:
                try:
                    return backup(client, settings, track_id)
                except MusicRateLimited:
                    logger.warning("备用音乐接口次数用完，暂停使用 %s 秒", BACKUP_PAUSE_SECONDS)
                    _backup_paused_until = time.monotonic() + BACKUP_PAUSE_SECONDS
                except MusicFetchFailed:
                    logger.warning("备用音乐接口也没有取到结果")
        if failure is not None:
            raise failure
        return ""
    finally:
        _lookups.release()


def get_track_audio(settings: Settings, track_id: str) -> str:
    """歌曲当前可用的播放地址；会员歌曲可能只有试听片段，或者没有。"""
    _require_track(settings, track_id)
    now = time.monotonic()
    with _cache_lock:
        url, expires_at = _audio.get(track_id, ("", float("-inf")))
    if now >= expires_at:
        url = _lookup(settings, track_id, sources.netease_audio, sources.backup_audio)
        lifetime = AUDIO_CACHE_SECONDS if url else NO_AUDIO_CACHE_SECONDS
        with _cache_lock:
            _audio[track_id] = (url, now + lifetime)
    if not url:
        raise MusicTrackNotFound()
    return url


def get_track_lyric(settings: Settings, track_id: str) -> str:
    """歌词很少变化，取到一次后一直使用本地副本；没有歌词时返回空字符串。"""
    _require_track(settings, track_id)
    saved = store.load_lyric(settings, track_id)
    if saved is not None:
        return saved
    text = _lookup(settings, track_id, sources.netease_lyric, sources.backup_lyric)
    if text.strip():
        store.save_lyric(settings, track_id, text)
    return text
