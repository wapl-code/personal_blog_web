from datetime import UTC, datetime

from pydantic import BaseModel, Field, field_validator


class MomentUpsert(BaseModel):
    content: str = Field(default="", max_length=5000)
    media_ids: list[int] = Field(default_factory=list)
    published_at: datetime | None = None

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        return value.strip()

    @field_validator("published_at")
    @classmethod
    def normalize_published_at(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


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
