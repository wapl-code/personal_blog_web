from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import GuestbookMessage, Media, Moment, Post, Project, User
from app.schemas.overview import (
    AdminOverview,
    GuestbookCount,
    MediaCount,
    PublishCount,
    RecentDraft,
    RecentPending,
)
from app.services.guestbook import list_admin_messages, to_message_summary

RECENT_LIMIT = 5
EXCERPT_LENGTH = 80


def _count_by_status(session: Session, model: type) -> dict[str, int]:
    rows = session.execute(select(model.status, func.count()).group_by(model.status))
    return {status: count for status, count in rows}


def _publish_count(session: Session, model: type) -> PublishCount:
    counts = _count_by_status(session, model)
    return PublishCount(published=counts.get("published", 0), draft=counts.get("draft", 0))


def _count(session: Session, model: type) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


def _excerpt(content: str) -> str:
    text = " ".join(content.split())
    return text if len(text) <= EXCERPT_LENGTH else f"{text[:EXCERPT_LENGTH]}…"


def get_overview(session: Session) -> AdminOverview:
    guestbook = _count_by_status(session, GuestbookMessage)
    media_count, media_bytes = session.execute(
        select(func.count(), func.coalesce(func.sum(Media.size), 0)).select_from(Media)
    ).one()
    drafts = session.execute(
        select(Post.id, Post.title, Post.updated_at)
        .where(Post.status == "draft")
        .order_by(Post.updated_at.desc(), Post.id.desc())
        .limit(RECENT_LIMIT)
    )
    pending, _total = list_admin_messages(session, 1, RECENT_LIMIT, "pending")
    return AdminOverview(
        status="ok",
        message="管理员权限验证通过",
        posts=_publish_count(session, Post),
        projects=_publish_count(session, Project),
        moments=_count(session, Moment),
        media=MediaCount(count=media_count, bytes=media_bytes),
        guestbook=GuestbookCount(
            pending=guestbook.get("pending", 0),
            approved=guestbook.get("approved", 0),
        ),
        users=_count(session, User),
        recent_drafts=[
            RecentDraft(id=row.id, title=row.title, updated_at=row.updated_at)
            for row in drafts
        ],
        recent_pending=[
            RecentPending(
                id=message.id,
                author_name=to_message_summary(message).author_name,
                excerpt=_excerpt(message.content),
                created_at=message.created_at,
            )
            for message in pending
        ],
    )
