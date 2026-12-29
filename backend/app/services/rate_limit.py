import hashlib
import math
from datetime import UTC, datetime, timedelta

from sqlalchemy import case, func, or_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import AuthRateLimit


def _key_hash(action: str, identifier: str) -> str:
    return hashlib.sha256(f"{action}\0{identifier}".encode("utf-8")).hexdigest()


def consume_rate_limit(
    session: Session,
    *,
    action: str,
    identifier: str,
    limit: int,
    window_seconds: int,
) -> int:
    """占用一次固定窗口计数；允许时返回 0，超出限制时返回还需等待的秒数。"""
    now = datetime.now(UTC)
    window = timedelta(seconds=window_seconds)
    # 计数被全部退回后，下一次重新开始计时。
    window_expired = or_(
        AuthRateLimit.window_started_at <= now - window, AuthRateLimit.count == 0
    )

    statement = (
        insert(AuthRateLimit)
        .values(
            key_hash=_key_hash(action, identifier),
            window_started_at=now,
            count=1,
        )
        .on_conflict_do_update(
            index_elements=[AuthRateLimit.key_hash],
            set_={
                "window_started_at": case(
                    (window_expired, now),
                    else_=AuthRateLimit.window_started_at,
                ),
                "count": case(
                    (window_expired, 1),
                    else_=AuthRateLimit.count + 1,
                ),
            },
        )
        .returning(AuthRateLimit.count, AuthRateLimit.window_started_at)
    )
    count, started_at = session.execute(statement).one()
    if count <= limit:
        return 0
    return max(1, math.ceil((started_at + window - now).total_seconds()))


def release_rate_limit(session: Session, *, action: str, identifier: str) -> None:
    """退回一次计数，用于操作没有真正完成的情况；由调用方提交。"""
    session.execute(
        update(AuthRateLimit)
        .where(AuthRateLimit.key_hash == _key_hash(action, identifier))
        .values(count=func.greatest(AuthRateLimit.count - 1, 0))
    )
