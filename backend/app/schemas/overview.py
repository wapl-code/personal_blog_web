from datetime import datetime

from pydantic import BaseModel


class PublishCount(BaseModel):
    published: int
    draft: int


class MediaCount(BaseModel):
    count: int
    bytes: int


class GuestbookCount(BaseModel):
    pending: int
    approved: int


class RecentDraft(BaseModel):
    id: int
    title: str
    updated_at: datetime


class RecentPending(BaseModel):
    id: int
    author_name: str
    excerpt: str
    created_at: datetime


class AdminOverview(BaseModel):
    status: str
    message: str
    posts: PublishCount
    projects: PublishCount
    moments: int
    media: MediaCount
    guestbook: GuestbookCount
    users: int
    recent_drafts: list[RecentDraft]
    recent_pending: list[RecentPending]
