import hashlib
from datetime import UTC, datetime, timedelta

from sqlalchemy import case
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
) -> bool:
    """占用一次固定窗口计数；返回本次请求是否仍在限制内。"""
    now = datetime.now(UTC)
    cutoff = now - timedelta(seconds=window_seconds)
    window_expired = AuthRateLimit.window_started_at <= cutoff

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
        .returning(AuthRateLimit.count)
    )
    count = session.scalar(statement)
    return count is not None and count <= limit
