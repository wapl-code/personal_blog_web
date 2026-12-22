from datetime import datetime

from pydantic import BaseModel, Field


class PhotoWallUpdate(BaseModel):
    media_ids: list[int] = Field(default_factory=list)


class PhotoWallItemSummary(BaseModel):
    id: int
    media_id: int
    sort_order: int
    original_name: str
    content_type: str
    size: int
    created_at: datetime
    url: str


class PhotoWallListResponse(BaseModel):
    items: list[PhotoWallItemSummary]
