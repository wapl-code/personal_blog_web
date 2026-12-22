"""验证音乐外部接口的读取、鉴权和错误降级。"""

import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.config import Settings
from app.core.security import hash_password
from app.db.session import create_db_engine
from app.main import app
from app.models import User
from app.schemas.music import MusicTrack
from app.services.music import (
    MusicFetchFailed,
    MusicRateLimited,
    _normalize_tracks,
)

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def music_client(monkeypatch):
    base_engine = create_db_engine(Settings())
    schema = f"test_{uuid4().hex}"
    config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    with base_engine.begin() as connection:
        connection.execute(CreateSchema(schema))
    try:
        url = base_engine.url.update_query_dict({"options": f"-csearch_path={schema}"})
        monkeypatch.setenv("DATABASE_URL", url.render_as_string(hide_password=False))
        monkeypatch.setenv("SESSION_COOKIE_SECURE", "false")
        monkeypatch.setenv("ALLOWED_ORIGINS", "http://127.0.0.1:5173")
        command.upgrade(config, "head")

        schema_engine = create_db_engine(Settings())
        with Session(schema_engine) as session:
            session.add(
                User(
                    email="reader@example.com",
                    password_hash=hash_password(PASSWORD),
                    display_name="Reader",
                    email_verified_at=datetime.now(UTC),
                )
            )
            session.commit()
        schema_engine.dispose()

        with TestClient(app) as client:
            yield client
    finally:
        with base_engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        base_engine.dispose()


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
