"""路由层的频率限制入口。"""

import math

from fastapi import Request
from sqlalchemy.orm import Session

from app.core.errors import api_error
from app.services.rate_limit import consume_rate_limit


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _format_wait(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} 秒"
    if seconds <= 59 * 60:
        return f"{math.ceil(seconds / 60)} 分钟"
    return f"{math.ceil(seconds / 3600)} 小时"


def enforce_rate_limit(
    session: Session,
    *,
    action: str,
    identifier: str,
    limit: int,
    window_seconds: int,
) -> None:
    retry_after = consume_rate_limit(
        session,
        action=action,
        identifier=identifier,
        limit=limit,
        window_seconds=window_seconds,
    )
    # 即使被限流也要保留本次计数，避免请求异常导致计数回滚。
    session.commit()
    if retry_after:
        raise api_error(
            429,
            "RATE_LIMITED",
            f"操作过于频繁，请 {_format_wait(retry_after)}后再试",
            headers={"Retry-After": str(retry_after)},
        )
