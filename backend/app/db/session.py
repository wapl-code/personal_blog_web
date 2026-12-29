from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import Settings


def create_db_engine(settings: Settings) -> Engine:
    url = make_url(settings.database_url.get_secret_value())
    # 固定会话时区，避免同一条数据在不同服务器上表现不同；保留 URL 中已有的 options。
    existing = url.query.get("options", "")
    if not isinstance(existing, str):
        existing = " ".join(existing)
    options = f"{existing} -ctimezone=UTC".strip()
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_timeout=5,
        # 异常信息里不带 SQL 参数，防止邮箱、哈希等进入日志。
        hide_parameters=True,
        connect_args={"connect_timeout": 3, "options": options},
    )


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        yield session


# scope="function"：路由函数返回后立即归还连接，而不是等响应体发送完。
# 否则慢速下载图片的客户端会一直占用连接池。所有路由都应使用这个别名，
# 混用其他 scope 会在同一个请求里创建两个会话。
SessionDep = Annotated[Session, Depends(get_session, scope="function")]
