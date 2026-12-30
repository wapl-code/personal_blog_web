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
    # 完整歌曲的秒数；备用接口不提供，为空。
    duration: float | None = None
    # 会员或付费歌曲，可能只有试听或没有音源。
    vip: bool = False


class MusicPlaylistResponse(BaseModel):
    tracks: list[MusicTrack]
