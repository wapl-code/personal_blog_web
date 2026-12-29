from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import DbInt


class MediaSummary(BaseModel):
    id: int
    original_name: str
    content_type: str
    size: int
    created_at: datetime
    url: str


class MediaListResponse(BaseModel):
    items: list[MediaSummary]
    total: int
    page: int
    page_size: int


class HomeSlideCreate(BaseModel):
    media_id: DbInt


class HomeSlideOrderUpdate(BaseModel):
    slide_ids: list[DbInt] = Field(default_factory=list)


class HomeSlideSummary(BaseModel):
    id: int
    media_id: int
    sort_order: int
    original_name: str
    content_type: str
    size: int
    created_at: datetime
    url: str


class HomeSlideListResponse(BaseModel):
    items: list[HomeSlideSummary]
