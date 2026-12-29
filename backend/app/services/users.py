"""启用和停用账号。"""

from datetime import UTC, datetime

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.core.security import normalize_email
from app.models import AuthSession, User


class UserNotFound(Exception):
    pass


class LastActiveAdmin(Exception):
    pass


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
        session.execute(
            update(AuthSession)
            .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
    session.commit()
    return changed
