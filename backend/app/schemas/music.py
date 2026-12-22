from pydantic import BaseModel


class MusicTrack(BaseModel):
    id: str
    title: str
    artist: str
    cover_url: str
    audio_url: str
    lyric_url: str


class MusicPlaylistResponse(BaseModel):
    tracks: list[MusicTrack]
