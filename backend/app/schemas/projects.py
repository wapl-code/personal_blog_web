import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

ProjectStatus = Literal["draft", "published"]

_SLUG_PATTERN = re.compile(r"^[\w-]+$")


def _normalize_url(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if value.startswith(("http://", "https://")):
        return value
    if value.startswith("/") and not value.startswith("//"):
        return value
    raise ValueError("链接必须以 http://、https:// 或 / 开头")


class ProjectUpsert(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=200)
    summary: str = Field(default="", max_length=500)
    description_md: str = ""
    cover_url: str | None = Field(default=None, max_length=500)
    demo_url: str | None = Field(default=None, max_length=500)
    repo_url: str | None = Field(default=None, max_length=500)
    status: ProjectStatus = "draft"
    sort_order: int = Field(default=0, ge=0, le=9999)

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
            raise ValueError("项目地址只能包含文字、数字、连字符和下划线")
        return value

    @field_validator("summary")
    @classmethod
    def strip_summary(cls, value: str) -> str:
        return value.strip()

    @field_validator("cover_url", "demo_url", "repo_url")
    @classmethod
    def normalize_url(cls, value: str | None) -> str | None:
        return _normalize_url(value)


class ProjectSummary(BaseModel):
    id: int
    title: str
    slug: str
    summary: str
    cover_url: str | None
    demo_url: str | None
    repo_url: str | None
    status: ProjectStatus
    sort_order: int
    published_at: datetime | None
    updated_at: datetime


class ProjectDetail(ProjectSummary):
    description_md: str
    created_at: datetime


class ProjectListResponse(BaseModel):
    items: list[ProjectSummary]
    total: int
    page: int
    page_size: int
