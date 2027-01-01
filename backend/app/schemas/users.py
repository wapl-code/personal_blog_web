from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AdminUser(BaseModel):
    id: int
    email: str
    display_name: str
    avatar_url: str | None
    role: Literal["user", "admin"]
    is_active: bool
    created_at: datetime
    message_count: int


class AdminUserListResponse(BaseModel):
    items: list[AdminUser]
    total: int
    page: int
    page_size: int


class AdminUserUpdate(BaseModel):
    is_active: bool
