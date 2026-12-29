from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import DbInt


class PhotoWallUpdate(BaseModel):
    media_ids: list[DbInt] = Field(default_factory=list)
    # 编辑页打开时的顺序；传入后与当前照片墙不一致就拒绝保存。
    expected_media_ids: list[DbInt] | None = None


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
