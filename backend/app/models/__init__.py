"""集中导入 ORM 模型，供 Alembic 发现表结构。"""

from app.db.base import Base
from app.models.auth import AuthRateLimit, AuthSession, EmailCode, User
from app.models.guestbook import GuestbookMessage
from app.models.media import HomeSlide, Media, PhotoWallItem
from app.models.moment import Moment, MomentImage
from app.models.post import Post, PostRevision, Tag
from app.models.project import Project
from app.models.site import Site

__all__ = [
    "AuthRateLimit",
    "AuthSession",
    "Base",
    "EmailCode",
    "GuestbookMessage",
    "HomeSlide",
    "Media",
    "Moment",
    "MomentImage",
    "PhotoWallItem",
    "Post",
    "PostRevision",
    "Project",
    "Site",
    "Tag",
    "User",
]
