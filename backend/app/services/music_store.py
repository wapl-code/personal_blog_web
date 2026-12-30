"""歌单和歌词的本地副本：上游不可用或服务重启后仍能显示。

文件放在上传目录的 cache/music 下，随上传目录一起备份；删掉后会重新获取。
写入失败只记录日志，不影响播放。
"""

import json
import logging
import os
import re
import tempfile
from pathlib import Path

from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.music import MusicTrack

logger = logging.getLogger(__name__)

_UNSAFE = re.compile(r"[^0-9A-Za-z_-]")


def _root(settings: Settings) -> Path:
    return Path(settings.upload_dir) / "cache" / "music"


def _playlist_path(settings: Settings) -> Path:
    return _root(settings) / f"playlist-{_UNSAFE.sub('_', settings.music_playlist_id)}.json"


def _lyric_path(settings: Settings, track_id: str) -> Path:
    return _root(settings) / "lyrics" / f"{_UNSAFE.sub('_', track_id)}.lrc"


def _write(path: Path, text: str) -> None:
    """先写临时文件再替换，多个进程同时写也不会留下半个文件。"""
    temporary = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as file:
            file.write(text)
        os.replace(temporary, path)
    except OSError as exc:
        logger.warning("保存音乐缓存失败：%s", exc)
        if temporary:
            Path(temporary).unlink(missing_ok=True)


def _read(path: Path) -> str | None:
    try:
        return path.read_bytes().decode("utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning("读取音乐缓存失败：%s", exc)
        return None


def save_playlist(settings: Settings, tracks: list[MusicTrack]) -> None:
    data = [track.model_dump() for track in tracks]
    _write(_playlist_path(settings), json.dumps(data, ensure_ascii=False, indent=1))


def load_playlist(settings: Settings) -> list[MusicTrack] | None:
    text = _read(_playlist_path(settings))
    if text is None:
        return None
    try:
        return [MusicTrack.model_validate(item) for item in json.loads(text)]
    except (TypeError, ValueError, ValidationError):
        logger.warning("本地歌单副本已损坏，将重新获取")
        return None


def save_lyric(settings: Settings, track_id: str, text: str) -> None:
    _write(_lyric_path(settings, track_id), text)


def load_lyric(settings: Settings, track_id: str) -> str | None:
    return _read(_lyric_path(settings, track_id))
