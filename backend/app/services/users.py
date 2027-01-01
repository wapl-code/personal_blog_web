"""查看、启用和停用账号。"""

from datetime import UTC, datetime

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.core.security import normalize_email
from app.models import AuthSession, GuestbookMessage, User
from app.schemas.users import AdminUser


class UserNotFound(Exception):
    pass


class LastActiveAdmin(Exception):
    pass


class AdminProtected(Exception):
    pass


def _message_count():
    return (
        select(func.count())
        .where(GuestbookMessage.user_id == User.id)
        .correlate(User)
        .scalar_subquery()
    )


def _to_admin_user(user: User, message_count: int) -> AdminUser:
    return AdminUser(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        message_count=message_count,
    )


def list_users(
    session: Session, page: int, page_size: int, *, q: str = "", active: bool | None = None
) -> tuple[list[AdminUser], int]:
    """按注册时间排列，新的在前；q 匹配邮箱或显示名称。"""
    conditions = []
    if q := q.strip():
        conditions.append(
            or_(
                User.email.icontains(q, autoescape=True),
                User.display_name.icontains(q, autoescape=True),
            )
        )
    if active is not None:
        conditions.append(User.is_active.is_(active))
    total = session.scalar(select(func.count()).select_from(User).where(*conditions)) or 0
    rows = session.execute(
        select(User, _message_count())
        .where(*conditions)
        .order_by(User.created_at.desc(), User.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [_to_admin_user(user, count) for user, count in rows], total


def _revoke_sessions(session: Session, user_id: int) -> None:
    session.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )


def set_reader_active(session: Session, user_id: int, *, active: bool) -> AdminUser:
    """后台使用：只处理普通用户，管理员账号只能在命令行停用。"""
    user = session.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise UserNotFound()
    if user.role == "admin":
        raise AdminProtected()
    user.is_active = active
    if not active:
        _revoke_sessions(session, user.id)
    session.commit()
    user, count = session.execute(
        select(User, _message_count()).where(User.id == user_id)
    ).one()
    return _to_admin_user(user, count)


def set_user_active(session: Session, email: str, *, active: bool) -> bool:
    """返回状态是否有变化。停用时同时让该账号的所有登录失效。"""
    email = normalize_email(email)
    # 同时锁定所有管理员，避免两个命令并行时把管理员全部停用。
    locked = session.scalars(
        select(User)
        .where(or_(User.email == email, User.role == "admin"))
        .order_by(User.id)
        .with_for_update()
    ).all()
    user = next((item for item in locked if item.email == email), None)
    if user is None:
        raise UserNotFound()
    if not active and user.role == "admin":
        if not any(
            item is not user and item.is_active and item.email_verified_at is not None
            for item in locked
        ):
            raise LastActiveAdmin()

    changed = user.is_active != active
    if changed:
        user.is_active = active
    if not active:
        _revoke_sessions(session, user.id)
    session.commit()
    return changed
