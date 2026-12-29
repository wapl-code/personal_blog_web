from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import GuestbookMessage
from app.schemas.guestbook import (
    GuestbookAdminMessage,
    GuestbookAdminUpdate,
    GuestbookMessageSummary,
)


class GuestbookEmpty(Exception):
    pass


class GuestbookUpdateEmpty(Exception):
    pass


class GuestbookChanged(Exception):
    pass


def _message_query():
    return select(GuestbookMessage).options(
        selectinload(GuestbookMessage.user)
    )


def create_message(
    session: Session, user_id: int, content: str
) -> GuestbookMessage:
    content = content.strip()
    if not content:
        raise GuestbookEmpty()
    message = GuestbookMessage(
        user_id=user_id,
        content=content,
        status="pending",
    )
    session.add(message)
    session.commit()
    return get_message(session, message.id)


def get_message(
    session: Session, message_id: int, *, for_update: bool = False
) -> GuestbookMessage | None:
    query = _message_query().where(GuestbookMessage.id == message_id)
    if for_update:
        query = query.with_for_update()
    return session.scalar(query)


def list_public_messages(
    session: Session, user_id: int, page: int, page_size: int
) -> tuple[list[GuestbookMessage], int]:
    visible = or_(
        GuestbookMessage.status == "approved",
        GuestbookMessage.user_id == user_id,
    )
    total = session.scalar(
        select(func.count()).select_from(GuestbookMessage).where(visible)
    ) or 0
    items = session.scalars(
        _message_query()
        .where(visible)
        .order_by(GuestbookMessage.created_at.desc(), GuestbookMessage.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def list_own_messages(
    session: Session, user_id: int, page: int, page_size: int
) -> tuple[list[GuestbookMessage], int]:
    total = (
        session.scalar(
            select(func.count())
            .select_from(GuestbookMessage)
            .where(GuestbookMessage.user_id == user_id)
        )
        or 0
    )
    items = session.scalars(
        _message_query()
        .where(GuestbookMessage.user_id == user_id)
        .order_by(GuestbookMessage.created_at.desc(), GuestbookMessage.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def get_own_message(
    session: Session, user_id: int, message_id: int, *, for_update: bool = False
) -> GuestbookMessage | None:
    query = _message_query().where(
        GuestbookMessage.id == message_id,
        GuestbookMessage.user_id == user_id,
    )
    if for_update:
        query = query.with_for_update()
    return session.scalar(query)


def list_admin_messages(
    session: Session,
    page: int,
    page_size: int,
    status: str | None = None,
) -> tuple[list[GuestbookMessage], int]:
    query = _message_query()
    count_statement = select(func.count()).select_from(GuestbookMessage)
    if status is not None:
        query = query.where(GuestbookMessage.status == status)
        count_statement = count_statement.where(
            GuestbookMessage.status == status
        )
    total = session.scalar(count_statement) or 0
    items = session.scalars(
        query.order_by(
            GuestbookMessage.created_at.desc(), GuestbookMessage.id.desc()
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def update_message(
    session: Session,
    message: GuestbookMessage,
    payload: GuestbookAdminUpdate,
) -> GuestbookMessage:
    """message 要用 get_message(..., for_update=True) 取得，版本比较才可靠。"""
    fields = payload.model_fields_set - {"expected_updated_at"}
    if not fields:
        raise GuestbookUpdateEmpty()
    if (
        payload.expected_updated_at is not None
        and payload.expected_updated_at != message.updated_at
    ):
        raise GuestbookChanged()
    if "status" in fields and payload.status is not None:
        message.status = payload.status
    if "reply" in fields:
        message.admin_reply = payload.reply or None
        message.replied_at = datetime.now(UTC) if payload.reply else None
    message.updated_at = func.clock_timestamp()
    session.commit()
    return get_message(session, message.id)


def update_own_message(
    session: Session, message: GuestbookMessage, content: str
) -> GuestbookMessage:
    content = content.strip()
    if not content:
        raise GuestbookEmpty()
    # 先锁定并重读：如果管理员刚刚通过审核，修改后的内容必须重新变为待审核。
    session.refresh(message, with_for_update=True)
    message.content = content
    message.status = "pending"
    message.admin_reply = None
    message.replied_at = None
    message.updated_at = func.clock_timestamp()
    session.commit()
    return get_message(session, message.id)


def delete_message(session: Session, message: GuestbookMessage) -> None:
    session.delete(message)
    session.commit()


def _author_name(message: GuestbookMessage) -> str:
    # 不能用邮箱代替，留言对所有登录用户可见。
    return message.user.display_name.strip() or "访客"


def to_message_summary(message: GuestbookMessage) -> GuestbookMessageSummary:
    return GuestbookMessageSummary(
        id=message.id,
        author_name=_author_name(message),
        author_avatar_url=message.user.avatar_url,
        author_is_admin=message.user.role == "admin",
        content=message.content,
        admin_reply=message.admin_reply,
        replied_at=message.replied_at,
        status=message.status,
        created_at=message.created_at,
    )


def to_admin_message(message: GuestbookMessage) -> GuestbookAdminMessage:
    summary = to_message_summary(message)
    return GuestbookAdminMessage(
        **summary.model_dump(),
        user_id=message.user_id,
        author_email=message.user.email,
        updated_at=message.updated_at,
    )
