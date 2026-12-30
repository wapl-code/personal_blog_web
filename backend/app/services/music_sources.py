"""音乐数据的来源：优先直连网易云，失败时使用 Meting 兼容接口。

这里只负责请求和整理数据；缓存、失败重试和本地副本见 music.py。
"""

import json
import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from urllib.parse import parse_qs, urlparse

import httpx

from app.core.config import Settings
from app.schemas.music import MusicTrack

logger = logging.getLogger(__name__)

_MAX_RESPONSE_BYTES = 5 * 1024 * 1024
_MAX_TRACKS = 1000
_DETAIL_BATCH = 200
# 直连正常时不到一秒就有结果，太慢就尽早换备用接口。
_NETEASE_TIMEOUT_SECONDS = 6.0
_NETEASE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/140.0 Safari/537.36"
    ),
    "Referer": "https://music.163.com/",
}
_NETEASE_AUDIO_DOMAIN = ".music.126.net"
# fee 为 1 是会员歌曲，4 是需要单独购买的专辑。
_PAID_FEES = frozenset({1, 4})


class MusicFetchFailed(Exception):
    pass


class MusicRateLimited(Exception):
    pass


def create_client(settings: Settings) -> httpx.Client:
    return httpx.Client(
        timeout=settings.music_fetch_timeout_seconds,
        follow_redirects=True,
        headers={"User-Agent": "wapl-blog/1.0"},
    )


@contextmanager
def _readable_errors() -> Iterator[None]:
    try:
        yield
    except httpx.TimeoutException as exc:
        raise MusicFetchFailed("音乐接口请求超时，请稍后再试") from exc
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        logger.warning("请求外部音乐接口失败：%s", type(exc).__name__)
        raise MusicFetchFailed("无法连接音乐接口，请稍后再试") from exc


def _fetch(client: httpx.Client, method: str, url: str, timeout: float, **options) -> bytes:
    # httpx 的超时只针对单次读写，这里再限制总时长，防止上游一点点地返回数据。
    deadline = time.monotonic() + timeout
    body = bytearray()
    with _readable_errors(), client.stream(method, url, timeout=timeout, **options) as response:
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
    return bytes(body)


def _parse(body: bytes) -> object:
    try:
        return json.loads(body)
    except ValueError as exc:
        raise MusicFetchFailed("音乐接口返回了无法解析的数据") from exc


def _to_https(value: object) -> str:
    url = str(value or "").strip()
    if url.startswith("http://"):
        return "https://" + url[7:]
    return url


# ---------- 网易云直连 ----------


def _netease(client: httpx.Client, settings: Settings, method: str, path: str, **options) -> dict:
    timeout = min(_NETEASE_TIMEOUT_SECONDS, settings.music_fetch_timeout_seconds)
    url = settings.music_netease_base_url.rstrip("/") + path
    payload = _parse(_fetch(client, method, url, timeout, headers=_NETEASE_HEADERS, **options))
    if not isinstance(payload, dict) or payload.get("code") != 200:
        code = payload.get("code") if isinstance(payload, dict) else None
        logger.warning("网易云没有返回数据：%s code=%.20r", path, code)
        raise MusicFetchFailed("音乐歌单不存在或暂时无法读取")
    return payload


def netease_playlist(
    client: httpx.Client, settings: Settings, videos: dict[str, str]
) -> list[MusicTrack]:
    payload = _netease(
        client,
        settings,
        "GET",
        "/api/v6/playlist/detail",
        params={"id": settings.music_playlist_id, "n": _MAX_TRACKS},
    )
    # tracks 只有前几首，trackIds 才是完整的歌单。
    entries = (payload.get("playlist") or {}).get("trackIds") or []
    ids = [entry["id"] for entry in entries[:_MAX_TRACKS]]
    songs: dict[int, dict] = {}
    for start in range(0, len(ids), _DETAIL_BATCH):
        batch = [{"id": song_id} for song_id in ids[start : start + _DETAIL_BATCH]]
        detail = _netease(
            client, settings, "POST", "/api/v3/song/detail", data={"c": json.dumps(batch)}
        )
        songs.update({song["id"]: song for song in detail.get("songs") or []})
    return [_netease_track(songs[song_id], videos) for song_id in ids if song_id in songs]


def _netease_track(song: dict, videos: dict[str, str]) -> MusicTrack:
    track_id = str(song["id"])
    cover = _to_https((song.get("al") or {}).get("picUrl"))
    artists = [artist.get("name") for artist in song.get("ar") or []]
    return MusicTrack(
        id=track_id,
        title=song.get("name") or "未知歌曲",
        artist="/".join(name for name in artists if name) or "未知歌手",
        cover_url=f"{cover}?param=500y500" if cover else "",
        # 播放和歌词地址由 music.py 统一换成站内地址。
        audio_url="netease",
        lyric_url="netease",
        video_id=videos.get(track_id, ""),
        duration=(song.get("dt") or 0) / 1000 or None,
        vip=song.get("fee") in _PAID_FEES,
    )


def netease_audio(client: httpx.Client, settings: Settings, track_id: str) -> str:
    """临时播放地址，约 20 分钟内有效；会员歌曲等没有音源时返回空字符串。"""
    payload = _netease(
        client,
        settings,
        "GET",
        "/api/song/enhance/player/url",
        params={"ids": f"[{track_id}]", "br": 320000},
    )
    items = payload.get("data") or [{}]
    url = _to_https(items[0].get("url"))
    host = urlparse(url).hostname or ""
    return url if host.endswith(_NETEASE_AUDIO_DOMAIN) else ""


def netease_lyric(client: httpx.Client, settings: Settings, track_id: str) -> str:
    payload = _netease(
        client,
        settings,
        "GET",
        "/api/song/lyric",
        params={"id": track_id, "lv": 1, "tv": -1},
    )
    return (payload.get("lrc") or {}).get("lyric") or ""


# ---------- Meting 兼容接口（备用） ----------


def _backup_params(kind: str, item_id: str) -> dict[str, str]:
    return {"server": "netease", "type": kind, "id": item_id}


def backup_playlist(
    client: httpx.Client, settings: Settings, videos: dict[str, str]
) -> list[MusicTrack]:
    body = _fetch(
        client,
        "GET",
        settings.music_api_base_url,
        settings.music_fetch_timeout_seconds,
        params=_backup_params("playlist", settings.music_playlist_id),
    )
    return normalize_backup_tracks(_parse(body), videos)


def backup_audio(client: httpx.Client, settings: Settings, track_id: str) -> str:
    """接口会跳转到真正的播放地址；会员歌曲通常得到 30 秒试听。"""
    with (
        _readable_errors(),
        client.stream(
            "GET",
            settings.music_api_base_url,
            params=_backup_params("url", track_id),
            follow_redirects=False,
        ) as response,
    ):
        if response.is_redirect:
            url = _to_https(response.headers.get("location"))
            return url if url.startswith("https://") else ""
        # 次数用完时返回 200 和一段 JSON 提示，而不是跳转。
        if response.status_code in (200, 429):
            raise MusicRateLimited()
    return ""


def backup_lyric(client: httpx.Client, settings: Settings, track_id: str) -> str:
    body = _fetch(
        client,
        "GET",
        settings.music_api_base_url,
        settings.music_fetch_timeout_seconds,
        params=_backup_params("lrc", track_id),
    )
    text = body.decode("utf-8", errors="replace")
    if text.lstrip().startswith("{"):
        raise MusicRateLimited()
    return text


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


def normalize_backup_tracks(
    payload: object, videos: dict[str, str] | None = None
) -> list[MusicTrack]:
    if isinstance(payload, dict):
        error = payload.get("error") or payload.get("message")
        if error:
            logger.warning("备用音乐接口不可用：%.200r", error)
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
