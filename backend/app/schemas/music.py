from pydantic import BaseModel


class MusicTrack(BaseModel):
    id: str
    title: str
    artist: str
    cover_url: str
    audio_url: str
    lyric_url: str
    # 对应的 B 站视频 BV 号，没有时为空。
    video_id: str = ""


class MusicPlaylistResponse(BaseModel):
    tracks: list[MusicTrack]
