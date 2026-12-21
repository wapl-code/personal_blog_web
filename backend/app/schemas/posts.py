import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

PostStatus = Literal["draft", "published"]

_SLUG_PATTERN = re.compile(r"^[\w-]+$")


class PostUpsert(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=200)
    summary: str = Field(default="", max_length=500)
    content_md: str = ""
    cover_url: str | None = Field(default=None, max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=20)
    status: PostStatus = "draft"

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("标题不能为空")
        return value

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, value: str) -> str:
        value = value.strip().lower()
        if not value or not _SLUG_PATTERN.fullmatch(value):
            raise ValueError("文章地址只能包含文字、数字、连字符和下划线")
        return value

    @field_validator("summary")
    @classmethod
    def strip_summary(cls, value: str) -> str:
        return value.strip()

    @field_validator("cover_url")
    @classmethod
    def normalize_cover_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for raw_name in value:
            name = " ".join(raw_name.strip().split())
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


class PostDetail(PostSummary):
    content_md: str
    created_at: datetime


class PostListResponse(BaseModel):
    items: list[PostSummary]
    total: int
    page: int
    page_size: int
