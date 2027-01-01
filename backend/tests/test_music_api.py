"""验证歌单、播放地址和歌词的获取，以及直连、备用接口和本地副本之间的切换。"""

import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from app.core.config import Settings
from app.schemas.music import MusicTrack
from app.services import music as music_service
from app.services import music_sources
from app.services.music import (
    MusicFetchFailed,
    MusicRateLimited,
    MusicTrackNotFound,
    clear_music_cache,
    fetch_music_playlist,
    get_track_audio,
    get_track_lyric,
)
from app.services.music_sources import normalize_backup_tracks as _normalize_tracks

PLAYLIST = [{"name": "一首歌", "artist": "甲", "url": "https://m.example/?id=1"}]


@pytest.fixture(autouse=True)
def empty_cache(monkeypatch, tmp_path):
    # 每个测试使用自己的本地副本目录。
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    clear_music_cache()
    yield
    clear_music_cache()

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def music_client(request):
    # 先判断再取 api_client：写成参数的话，跳过之前就会去连接数据库。
    if os.getenv("RUN_DB_TESTS") != "1":
        pytest.skip("需要本地 PostgreSQL")
    return request.getfixturevalue("api_client")()


def login(client):
    response = client.post(
        "/api/auth/login/password",
        json={"email": "reader@example.com", "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200


def test_music_requires_login(music_client):
    assert music_client.get("/api/music").status_code == 401


def test_music_returns_tracks_with_unavailable_url_preserved(music_client, monkeypatch):
    login(music_client)
    tracks = [
        MusicTrack(
            id="1",
            title="测试歌曲",
            artist="测试歌手",
            cover_url="https://example.com/cover.jpg",
            audio_url="https://example.com/song.mp3",
            lyric_url="https://example.com/song.lrc",
        ),
        MusicTrack(
            id="2",
            title="暂不可用",
            artist="歌手",
            cover_url="",
            audio_url="",
            lyric_url="",
        ),
    ]
    monkeypatch.setattr("app.api.music.fetch_music_playlist", lambda settings: tracks)

    response = music_client.get("/api/music")
    assert response.status_code == 200
    data = response.json()
    assert data["tracks"][0]["title"] == "测试歌曲"
    assert data["tracks"][0]["audio_url"] == "https://example.com/song.mp3"
    assert data["tracks"][1]["audio_url"] == ""


def test_music_rate_limit_returns_explicit_error(music_client, monkeypatch):
    login(music_client)

    def fail(settings):
        raise MusicRateLimited()

    monkeypatch.setattr("app.api.music.fetch_music_playlist", fail)
    response = music_client.get("/api/music")
    assert response.status_code == 429
    assert response.json()["detail"]["code"] == "MUSIC_RATE_LIMITED"
    assert response.headers["retry-after"] == "30"
    assert "30 秒" in response.json()["detail"]["message"]


def test_music_fetch_failure_returns_explicit_error(music_client, monkeypatch):
    login(music_client)

    def fail(settings):
        raise MusicFetchFailed("音乐接口请求超时，请稍后再试")

    monkeypatch.setattr("app.api.music.fetch_music_playlist", fail)
    response = music_client.get("/api/music")
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "MUSIC_FETCH_FAILED"
    assert "超时" in response.json()["detail"]["message"]


def test_normalize_tracks_handles_meting_payload_and_missing_urls():
    tracks = _normalize_tracks(
        [
            {
                "name": "一首歌",
                "artist": ["甲", "乙"],
                "url": "https://api.example/meting/?type=url&id=123",
                "pic": "http://img.example/cover.jpg",
                "lrc": "https://api.example/meting/?type=lrc&id=123",
            },
            {"name": "没有音源", "artist": "丙", "url": ""},
        ]
    )
    assert tracks[0].id == "123"
    assert tracks[0].artist == "甲, 乙"
    assert tracks[0].cover_url == "https://img.example/cover.jpg"
    assert tracks[1].audio_url == ""


def test_normalize_tracks_rejects_unknown_playlist():
    with pytest.raises(MusicFetchFailed):
        _normalize_tracks({"error": "unknown playlist id"})


def test_music_releases_database_connection_while_waiting(music_client, monkeypatch):
    login(music_client)
    engine = music_client.app.state.engine
    held = []

    def fetch(settings):
        held.append(engine.pool.checkedout())
        return []

    monkeypatch.setattr("app.api.music.fetch_music_playlist", fetch)
    assert music_client.get("/api/music").status_code == 200
    assert held == [0]


class Upstream:
    """可以控制返回内容的网易云（默认不可用）和备用接口。"""

    def __init__(self):
        self.requests = []
        self.reply = lambda request: httpx.Response(200, json=PLAYLIST)
        self.netease_requests = []
        self.netease = lambda request: httpx.Response(503)

    def handle(self, request):
        if request.url.host == "netease.example":
            self.netease_requests.append(request)
            return self.netease(request)
        self.requests.append(request)
        return self.reply(request)


@pytest.fixture
def upstream(monkeypatch):
    server = Upstream()
    monkeypatch.setattr(
        music_service,
        "_create_client",
        lambda settings: httpx.Client(transport=httpx.MockTransport(server.handle)),
    )
    return server


@pytest.fixture
def clock(monkeypatch):
    """只让音乐服务看到的时间前进。"""
    offset = [0.0]
    monotonic = time.monotonic

    class Clock:
        @staticmethod
        def monotonic():
            return monotonic() + offset[0]

    monkeypatch.setattr(music_service, "time", Clock)
    monkeypatch.setattr(music_sources, "time", Clock)

    def advance(seconds):
        offset[0] += seconds

    return advance


def settings(**options):
    defaults = {
        "music_netease_base_url": "https://netease.example",
        "music_api_base_url": "https://music.example/meting/",
    }
    return Settings(**{**defaults, **options})


def test_fetch_sends_playlist_id_and_caches_until_expiry(upstream, clock):
    options = settings(music_playlist_id="42", music_cache_seconds=300)
    first = fetch_music_playlist(options)
    assert first[0].title == "一首歌"
    assert dict(upstream.requests[0].url.params) == {
        "server": "netease",
        "type": "playlist",
        "id": "42",
    }
    # 调用方修改结果不影响缓存。
    first[0].title = "改名"
    assert fetch_music_playlist(options)[0].title == "一首歌"
    assert len(upstream.requests) == 1

    clock(301)
    fetch_music_playlist(options)
    assert len(upstream.requests) == 2


def _raise_timeout(request):
    raise httpx.ReadTimeout("slow", request=request)


def _raise_connect_error(request):
    raise httpx.ConnectError("refused", request=request)


@pytest.mark.parametrize(
    ("reply", "error", "message"),
    [
        (_raise_timeout, MusicFetchFailed, "超时"),
        (_raise_connect_error, MusicFetchFailed, "无法连接"),
        (lambda request: httpx.Response(500), MusicFetchFailed, "返回异常"),
        (lambda request: httpx.Response(429), MusicRateLimited, None),
        (lambda request: httpx.Response(200, text="<html>"), MusicFetchFailed, "无法解析"),
        (lambda request: httpx.Response(200, json={"a": 1}), MusicFetchFailed, "格式"),
        (
            lambda request: httpx.Response(200, content=b"[" + b" " * 6_000_000 + b"]"),
            MusicFetchFailed,
            "过大",
        ),
    ],
)
def test_failure_is_reported_cached_briefly_and_then_retried(
    upstream, clock, reply, error, message
):
    good_reply, upstream.reply = upstream.reply, reply
    for _ in range(3):
        with pytest.raises(error, match=message):
            fetch_music_playlist(settings())
    assert len(upstream.requests) == 1

    upstream.reply = good_reply
    clock(31)
    assert fetch_music_playlist(settings())[0].title == "一首歌"


def test_last_good_playlist_is_used_when_refresh_fails(upstream, clock):
    options = settings(music_cache_seconds=60)
    fetch_music_playlist(options)
    upstream.reply = lambda request: httpx.Response(500)
    clock(61)
    for _ in range(3):
        assert fetch_music_playlist(options)[0].title == "一首歌"
    # 失败后短时间内不再重复请求。
    assert len(upstream.requests) == 2

    upstream.reply = lambda request: httpx.Response(200, json=[{"name": "新歌"}])
    clock(31)
    assert fetch_music_playlist(options)[0].title == "新歌"


def test_slow_trickling_upstream_is_cut_off(upstream, clock):
    class Trickle(httpx.SyncByteStream):
        def __iter__(self):
            for _ in range(100):
                clock(3)
                yield b" "

    upstream.reply = lambda request: httpx.Response(200, stream=Trickle())
    with pytest.raises(MusicFetchFailed, match="超时"):
        fetch_music_playlist(settings(music_fetch_timeout_seconds=5))


@pytest.mark.parametrize("cache_seconds", [0, 300])
def test_concurrent_callers_cause_one_request(upstream, cache_seconds):
    release = threading.Event()
    good_reply = upstream.reply

    def slow(request):
        release.wait(5)
        return good_reply(request)

    upstream.reply = slow
    options = settings(music_cache_seconds=cache_seconds)
    with ThreadPoolExecutor(6) as pool:
        futures = [pool.submit(fetch_music_playlist, options) for _ in range(6)]
        time.sleep(0.2)
        release.set()
        assert [future.result()[0].title for future in futures] == ["一首歌"] * 6
    assert len(upstream.requests) == 1


def test_refresh_does_not_block_others_when_old_playlist_exists(upstream, clock):
    options = settings(music_cache_seconds=60)
    fetch_music_playlist(options)
    clock(61)
    entered, release = threading.Event(), threading.Event()

    def slow(request):
        entered.set()
        release.wait(5)
        return httpx.Response(200, json=[{"name": "新歌"}])

    upstream.reply = slow
    with ThreadPoolExecutor(1) as pool:
        refreshing = pool.submit(fetch_music_playlist, options)
        assert entered.wait(5)
        assert fetch_music_playlist(options)[0].title == "一首歌"
        release.set()
        assert refreshing.result()[0].title == "新歌"


def test_waiting_callers_are_limited(upstream, monkeypatch):
    monkeypatch.setattr(music_service, "_MAX_WAITERS", 1)
    entered, release = threading.Event(), threading.Event()

    def slow(request):
        entered.set()
        release.wait(5)
        return httpx.Response(200, json=PLAYLIST)

    upstream.reply = slow
    with ThreadPoolExecutor(3) as pool:
        first = pool.submit(fetch_music_playlist, settings())
        assert entered.wait(5)
        others = [pool.submit(fetch_music_playlist, settings()) for _ in range(2)]
        time.sleep(0.2)
        # 一个在等待，另一个立即收到提示，不占用线程。
        rejected = [future for future in others if future.done()]
        assert len(rejected) == 1
        with pytest.raises(MusicFetchFailed, match="正在加载"):
            rejected[0].result()
        release.set()
        assert first.result()[0].title == "一首歌"


def test_tracks_carry_configured_video_and_bad_entries_are_ignored():
    settings = Settings(
        _env_file=None,
        database_url="postgresql://unused",
        music_videos="1: BV1V9dABuEQ4 ,2:javascript,坏的,",
    )
    assert settings.music_video_map == {"1": "BV1V9dABuEQ4"}
    assert any("MUSIC_VIDEOS" in item for item in settings.configuration_warnings())

    tracks = _normalize_tracks(
        [*PLAYLIST, {"name": "另一首", "url": "https://m.example/?id=2"}],
        settings.music_video_map,
    )
    assert [track.video_id for track in tracks] == ["BV1V9dABuEQ4", ""]


def test_default_music_videos_are_valid():
    settings = Settings(_env_file=None, database_url="postgresql://unused")
    assert len(settings.music_video_map) == 2
    assert not any("MUSIC_VIDEOS" in item for item in settings.configuration_warnings())


# ---------- 直连网易云 ----------

SONGS = [
    {
        "id": 11,
        "name": "免费歌",
        "fee": 8,
        "dt": 200500,
        "ar": [{"name": "甲"}, {"name": "乙"}],
        "al": {"picUrl": "http://p1.music.126.net/a.jpg"},
    },
    {"id": 22, "name": "会员歌", "fee": 1, "dt": 180000, "ar": [], "al": {}},
]
CDN = "http://m801.music.126.net/20260101/song.mp3"


class Netease:
    """按路径返回网易云格式的数据；audio 和 lyric 可以逐首修改。"""

    def __init__(self):
        self.audio = {11: CDN, 22: None}
        self.lyric = "[00:01.00]第一句"

    def __call__(self, request):
        path = request.url.path
        if path == "/api/v6/playlist/detail":
            ids = [{"id": 22}, {"id": 11}, {"id": 33}]
            return self.ok(playlist={"trackIds": ids, "tracks": SONGS[:1]})
        if path == "/api/v3/song/detail":
            return self.ok(songs=SONGS)
        if path == "/api/song/enhance/player/url":
            song_id = int(request.url.params["ids"].strip("[]"))
            return self.ok(data=[{"id": song_id, "url": self.audio[song_id]}])
        if path == "/api/song/lyric":
            return self.ok(lrc={"lyric": self.lyric})
        raise AssertionError(path)

    @staticmethod
    def ok(**data):
        return httpx.Response(200, json={"code": 200, **data})


@pytest.fixture
def netease(upstream):
    upstream.netease = Netease()
    return upstream.netease


def test_playlist_comes_directly_from_netease_in_order(upstream, netease):
    tracks = fetch_music_playlist(settings(music_videos="22:BV1V9dABuEQ4"))
    # 已下架、没有详情的歌曲（33）不显示。
    assert [track.title for track in tracks] == ["会员歌", "免费歌"]
    vip, free = tracks
    assert (vip.vip, vip.video_id, vip.duration, vip.cover_url) == (True, "BV1V9dABuEQ4", 180, "")
    assert (free.vip, free.artist, free.duration) == (False, "甲/乙", 200.5)
    assert free.cover_url == "https://p1.music.126.net/a.jpg?param=500y500"
    assert free.audio_url == "/api/music/tracks/11/audio"
    assert free.lyric_url == "/api/music/tracks/11/lyric"
    assert upstream.requests == []


@pytest.mark.parametrize(
    "reply",
    [
        _raise_timeout,
        lambda request: httpx.Response(200, json={"code": -460, "message": "Cheating"}),
        lambda request: httpx.Response(200, json={"code": 200, "playlist": {"trackIds": [{}]}}),
    ],
)
def test_backup_is_used_when_netease_is_blocked_or_changes_format(upstream, reply):
    upstream.netease = reply
    tracks = fetch_music_playlist(settings())
    assert tracks[0].title == "一首歌"
    assert tracks[0].audio_url == "/api/music/tracks/1/audio"


def test_no_backup_configured(upstream):
    with pytest.raises(MusicFetchFailed):
        fetch_music_playlist(settings(music_api_base_url=""))
    assert upstream.requests == []


def test_saved_playlist_survives_restart_when_everything_is_down(upstream, netease, clock):
    fetch_music_playlist(settings())
    clear_music_cache()  # 相当于重启服务
    upstream.netease = upstream.reply = _raise_connect_error
    assert [track.title for track in fetch_music_playlist(settings())] == ["会员歌", "免费歌"]
    # 恢复后换回最新内容。
    upstream.reply = lambda request: httpx.Response(200, json=PLAYLIST)
    clock(31)
    assert [track.title for track in fetch_music_playlist(settings())] == ["一首歌"]


def test_damaged_saved_playlist_is_ignored(upstream, netease, tmp_path):
    fetch_music_playlist(settings())
    (saved,) = (tmp_path / "cache" / "music").glob("playlist-*.json")
    saved.write_text("{坏的", encoding="utf-8")
    clear_music_cache()
    assert len(fetch_music_playlist(settings())) == 2


def test_backup_playlist_keeps_known_details(upstream, netease, clock):
    fetch_music_playlist(settings())
    upstream.netease = _raise_timeout
    upstream.reply = lambda request: httpx.Response(
        200,
        json=[
            {"name": "免费歌", "url": "https://m.example/?id=11", "pic": "https://m.example/x"},
            {"name": "新歌", "url": "https://m.example/?id=44"},
        ],
    )
    clock(301)
    first, second = fetch_music_playlist(settings())
    assert first.duration == 200.5 and "126.net" in first.cover_url
    assert second.title == "新歌" and second.duration is None


def test_audio_address_is_cached_and_renewed(upstream, netease, clock):
    options = settings()
    https = CDN.replace("http://", "https://")
    assert get_track_audio(options, "11") == https
    count = len(upstream.netease_requests)
    assert get_track_audio(options, "11") == https
    assert len(upstream.netease_requests) == count

    netease.audio[11] = CDN.replace("song", "renewed")
    clock(music_service.AUDIO_CACHE_SECONDS + 1)
    assert get_track_audio(options, "11").endswith("renewed.mp3")
    assert upstream.requests == []


def test_vip_song_uses_trial_from_backup(upstream, netease):
    upstream.reply = lambda request: httpx.Response(302, headers={"location": CDN})
    assert get_track_audio(settings(), "22").startswith("https://m801.music.126.net/")
    assert dict(upstream.requests[0].url.params) == {"server": "netease", "type": "url", "id": "22"}


def test_exhausted_backup_is_paused(upstream, netease, clock):
    upstream.reply = lambda request: httpx.Response(200, json={"message": "请求次数已达上限"})
    for _ in range(3):
        with pytest.raises(MusicTrackNotFound):
            get_track_audio(settings(), "22")
        clock(music_service.NO_AUDIO_CACHE_SECONDS + 1)
    assert len(upstream.requests) == 1
    clock(music_service.BACKUP_PAUSE_SECONDS)
    upstream.reply = lambda request: httpx.Response(302, headers={"location": CDN})
    assert get_track_audio(settings(), "22")


def test_unexpected_audio_host_is_not_used(upstream, netease):
    netease.audio[11] = "https://evil.example/a.mp3"
    upstream.reply = lambda request: httpx.Response(302, headers={"location": "javascript:alert(1)"})
    with pytest.raises(MusicTrackNotFound):
        get_track_audio(settings(), "11")


def test_only_songs_in_the_playlist_are_served(upstream, netease):
    for lookup in (get_track_audio, get_track_lyric):
        with pytest.raises(MusicTrackNotFound):
            lookup(settings(), "999")


def test_lyric_is_fetched_once_and_kept(upstream, netease):
    assert get_track_lyric(settings(), "11") == "[00:01.00]第一句"
    clear_music_cache()
    upstream.netease = upstream.reply = _raise_connect_error
    assert get_track_lyric(settings(), "11") == "[00:01.00]第一句"


def test_missing_lyric_is_not_saved(upstream, netease, tmp_path):
    netease.lyric = ""
    upstream.reply = lambda request: httpx.Response(200, text="")
    assert get_track_lyric(settings(), "11") == ""
    assert not (tmp_path / "cache" / "music" / "lyrics").exists()


def test_unwritable_cache_folder_does_not_break_music(upstream, netease, tmp_path):
    (tmp_path / "cache").write_text("这里是一个文件，建不了目录", encoding="utf-8")
    assert len(fetch_music_playlist(settings())) == 2
    assert get_track_lyric(settings(), "11")


def test_track_endpoints(music_client, monkeypatch):
    monkeypatch.setattr("app.api.music.get_track_audio", lambda settings, track_id: f"https://a.example/{track_id}")
    monkeypatch.setattr("app.api.music.get_track_lyric", lambda settings, track_id: "[00:01.00]词")
    assert music_client.get("/api/music/tracks/11/audio").status_code == 401
    assert music_client.get("/api/music/tracks/11/lyric").status_code == 401
    login(music_client)

    audio = music_client.get("/api/music/tracks/11/audio", follow_redirects=False)
    assert (audio.status_code, audio.headers["location"]) == (302, "https://a.example/11")
    assert audio.headers["cache-control"] == "no-store"
    lyric = music_client.get("/api/music/tracks/11/lyric")
    assert lyric.text == "[00:01.00]词"
    assert lyric.headers["content-type"].startswith("text/plain")
    assert music_client.get("/api/music/tracks/abc/audio").status_code == 422

    def missing(settings, track_id):
        raise MusicTrackNotFound()

    monkeypatch.setattr("app.api.music.get_track_audio", missing)
    response = music_client.get("/api/music/tracks/11/audio")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "MUSIC_TRACK_UNAVAILABLE"
