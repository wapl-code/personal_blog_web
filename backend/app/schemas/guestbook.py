from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

GuestbookStatus = Literal["pending", "approved"]


class GuestbookCreate(BaseModel):
    content: str = Field(max_length=2000)

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        return value.strip()


class GuestbookAdminUpdate(BaseModel):
    status: GuestbookStatus | None = None
    reply: str | None = Field(default=None, max_length=2000)

    @field_validator("reply")
    @classmethod
    def normalize_reply(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class GuestbookMessageSummary(BaseModel):
    id: int
    author_name: str
    author_avatar_url: str | None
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
