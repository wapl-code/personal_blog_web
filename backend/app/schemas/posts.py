from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import CleanText, Markdown, Slug, Summary, Title, UtcDatetime, WebUrl

PostStatus = Literal["draft", "published"]


class PostUpsert(BaseModel):
    title: Title
    slug: Slug
    summary: Summary = ""
    content_md: Markdown = ""
    cover_url: WebUrl = None
    tags: list[CleanText] = Field(default_factory=list, max_length=20)
    status: PostStatus = "draft"
    # 不传或为空时：首次发布取当前时间，之后保持不变。
    # 晚于当前时间表示定时发布，到时间后读者才能看到。
    published_at: UtcDatetime | None = None
    # 编辑器读到的 updated_at；传入后与当前值不一致就拒绝保存。
    expected_updated_at: UtcDatetime | None = None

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


class PostRevisionSummary(BaseModel):
    id: int
    title: str
    saved_at: datetime
    # 正文字数，方便辨认是哪一版。
    length: int


class PostRevisionDetail(PostRevisionSummary):
    summary: str
    content_md: str


class PostRevisionListResponse(BaseModel):
    items: list[PostRevisionSummary]


class PostListResponse(BaseModel):
    items: list[PostSummary]
    total: int
    page: int
    page_size: int
