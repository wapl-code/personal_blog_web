from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field

from app.schemas.common import DbInt, StrippedText, UtcDatetime


class MomentUpsert(BaseModel):
    content: Annotated[StrippedText, Field(max_length=5000)] = ""
    media_ids: list[DbInt] = Field(default_factory=list)
    published_at: UtcDatetime | None = None
    # 编辑器读到的 updated_at；传入后与当前值不一致就拒绝保存。
    expected_updated_at: UtcDatetime | None = None


class MomentImageSummary(BaseModel):
    id: int
    media_id: int
    sort_order: int
    original_name: str
    content_type: str
    size: int
    created_at: datetime
    url: str


class MomentSummary(BaseModel):
    id: int
    content: str
    published_at: datetime
    created_at: datetime
    updated_at: datetime
    images: list[MomentImageSummary]


class MomentListResponse(BaseModel):
    items: list[MomentSummary]
    total: int
    page: int
    page_size: int
