from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import CleanText, Markdown, Slug, Summary, Title, UtcDatetime, WebUrl

PostStatus = Literal["draft", "published"]

# 容忍电脑与服务器之间的时钟误差。
_FUTURE_TOLERANCE = timedelta(minutes=5)


class PostUpsert(BaseModel):
    title: Title
    slug: Slug
    summary: Summary = ""
    content_md: Markdown = ""
    cover_url: WebUrl = None
    tags: list[CleanText] = Field(default_factory=list, max_length=20)
    status: PostStatus = "draft"
    # 不传或为空时：首次发布取当前时间，之后保持不变。
    published_at: UtcDatetime | None = None
    # 编辑器读到的 updated_at；传入后与当前值不一致就拒绝保存。
    expected_updated_at: UtcDatetime | None = None

    @field_validator("published_at")
    @classmethod
    def reject_future(cls, value: datetime | None) -> datetime | None:
        if value is not None and value > datetime.now(UTC) + _FUTURE_TOLERANCE:
            raise ValueError("发布时间不能晚于当前时间")
        return value

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for raw_name in value:
            name = " ".join(raw_name.split())
            if not name:
                continue
            if len(name) > 50:
                raise ValueError("单个标签不能超过 50 个字符")
            key = name.casefold()
            if key in seen:
                continue
            seen.add(key)
            cleaned.append(name)
        return cleaned


class PostSummary(BaseModel):
    id: int
    title: str
    slug: str
    summary: str
    cover_url: str | None
    status: PostStatus
    published_at: datetime | None
    updated_at: datetime
    tags: list[str]
    reading_minutes: int


class PostLink(BaseModel):
    title: str
    slug: str


class PostDetail(PostSummary):
    content_md: str
    created_at: datetime
    # 只在公开接口返回：previous 是更早的一篇，next 是更新的一篇。
    previous: PostLink | None = None
    next: PostLink | None = None


class PostListResponse(BaseModel):
    items: list[PostSummary]
    total: int
    page: int
    page_size: int
