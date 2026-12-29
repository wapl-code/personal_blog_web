"""清理过期的登录会话、验证码和限流记录。"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, delete, or_, select
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.models import AuthRateLimit, AuthSession, EmailCode

SESSION_KEEP_DAYS = 7
EMAIL_CODE_KEEP_DAYS = 1
# 必须长于最长的限流窗口（1 天），否则会提前解除限制。
RATE_LIMIT_KEEP_DAYS = 2
_BATCH_SIZE = 1000


@dataclass(frozen=True, slots=True)
class PurgeResult:
    sessions: int
    email_codes: int
    rate_limits: int


def purge_expired(session: Session) -> PurgeResult:
    """可以随时重复执行；分批提交，不会长时间占用锁。"""
    now = datetime.now(UTC)
    session_cutoff = now - timedelta(days=SESSION_KEEP_DAYS)
    return PurgeResult(
        sessions=_delete_in_batches(
            session,
            AuthSession.id,
            or_(
                AuthSession.expires_at < session_cutoff,
                AuthSession.revoked_at < session_cutoff,
            ),
        ),
        email_codes=_delete_in_batches(
            session,
            EmailCode.id,
            EmailCode.created_at < now - timedelta(days=EMAIL_CODE_KEEP_DAYS),
        ),
        rate_limits=_delete_in_batches(
            session,
            AuthRateLimit.key_hash,
            AuthRateLimit.window_started_at < now - timedelta(days=RATE_LIMIT_KEEP_DAYS),
        ),
    )


def _delete_in_batches(
    session: Session,
    key: InstrumentedAttribute,
    expired: ColumnElement[bool],
) -> int:
    total = 0
    # 跳过正在使用的行，不与登录请求互相等待。
    batch = select(key).where(expired).limit(_BATCH_SIZE).with_for_update(skip_locked=True)
    while True:
        keys = session.scalars(batch).all()
        if keys:
            session.execute(
                delete(key.class_)
                .where(key.in_(keys))
                .execution_options(synchronize_session=False)
            )
        session.commit()
        total += len(keys)
        if len(keys) < _BATCH_SIZE:
            return total
