from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.schemas.common import StrippedText, UtcDatetime

GuestbookStatus = Literal["pending", "approved"]


class GuestbookCreate(BaseModel):
    content: Annotated[StrippedText, Field(max_length=2000)]


class GuestbookAdminUpdate(BaseModel):
    status: GuestbookStatus | None = None
    reply: Annotated[StrippedText, Field(max_length=2000)] | None = None
    # 审核时看到的 updated_at；留言在此之后被修改就拒绝操作。
    expected_updated_at: UtcDatetime | None = None


class GuestbookMessageSummary(BaseModel):
    id: int
    author_name: str
    author_avatar_url: str | None
    author_is_admin: bool
    content: str
    admin_reply: str | None
    replied_at: datetime | None
    status: GuestbookStatus
    created_at: datetime


class GuestbookAdminMessage(GuestbookMessageSummary):
    user_id: int
    author_email: str
    updated_at: datetime


class GuestbookListResponse(BaseModel):
    items: list[GuestbookMessageSummary]
    total: int
    page: int
    page_size: int


class GuestbookAdminListResponse(BaseModel):
    items: list[GuestbookAdminMessage]
    total: int
    page: int
    page_size: int
