from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import (
    Markdown,
    Slug,
    StrippedText,
    Summary,
    Title,
    UtcDatetime,
    WebUrl,
)

ProjectStatus = Literal["draft", "published"]

MAX_TECH_ITEMS = 12
MAX_TECH_LENGTH = 30


class ProjectUpsert(BaseModel):
    title: Title
    slug: Slug
    summary: Summary = ""
    description_md: Markdown = ""
    cover_url: WebUrl = None
    demo_url: WebUrl = None
    repo_url: WebUrl = None
    # 旧客户端不会提交以下三项，未提交时保留原值；role 和 period 传空表示清除。
    tech_stack: list[StrippedText] | None = Field(default=None, max_length=MAX_TECH_ITEMS)
    role: Annotated[StrippedText, Field(max_length=80)] | None = None
    period: Annotated[StrippedText, Field(max_length=60)] | None = None
    status: ProjectStatus = "draft"
    sort_order: int = Field(default=0, ge=0, le=9999)
    # 编辑器读到的 updated_at；传入后与当前值不一致就拒绝保存。
    expected_updated_at: UtcDatetime | None = None

    @field_validator("tech_stack")
    @classmethod
    def clean_tech_stack(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned: dict[str, str] = {}
        for name in value:
            if len(name) > MAX_TECH_LENGTH:
                raise ValueError(f"单项技术不能超过 {MAX_TECH_LENGTH} 个字符")
            if name:
                cleaned.setdefault(name.casefold(), name)
        return list(cleaned.values())


class ProjectSummary(BaseModel):
    id: int
    title: str
    slug: str
    summary: str
    cover_url: str | None
    demo_url: str | None
    repo_url: str | None
    tech_stack: list[str]
    role: str | None
    period: str | None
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
