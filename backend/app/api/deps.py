import logging
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.core.errors import api_error
from app.core.security import SESSION_COOKIE_NAME
from app.db.session import SessionDep
from app.models import User
from app.services.auth import AuthenticatedSession, find_authenticated_session
from app.services.email import SmtpEmailSender
from app.services.reading import open_sections

logger = logging.getLogger(__name__)

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})


def verify_request_source(request: Request) -> None:
    """拦截跨站表单等无法通过同源自定义请求头的写请求。"""
    if request.method in SAFE_METHODS:
        return

    if request.headers.get("x-requested-with") != "XMLHttpRequest":
        raise api_error(403, "CSRF_CHECK_FAILED", "请求来源校验失败")

    origin = request.headers.get("origin")
    allowed_origins = request.app.state.settings.allowed_origin_set
    if origin and origin.rstrip("/") not in allowed_origins:
        raise api_error(403, "CSRF_CHECK_FAILED", "请求来源校验失败")


def get_current_auth(
    request: Request,
    session: SessionDep,
) -> AuthenticatedSession:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise api_error(401, "AUTH_REQUIRED", "请先登录")

    try:
        authenticated = find_authenticated_session(session, token)
    except SQLAlchemyError as exc:
        logger.error("读取登录会话失败", exc_info=exc)
        raise api_error(503, "SERVICE_UNAVAILABLE", "认证服务暂不可用") from exc

    if authenticated is None:
        raise api_error(401, "AUTH_REQUIRED", "请先登录")
    return authenticated


def get_current_user(
    authenticated: Annotated[AuthenticatedSession, Depends(get_current_auth)],
) -> User:
    return authenticated.user


def get_current_admin(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    if user.role != "admin":
        raise api_error(403, "FORBIDDEN", "没有管理员权限")
    return user


def get_email_sender(request: Request) -> SmtpEmailSender:
    return SmtpEmailSender(request.app.state.settings)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_optional_user(request: Request, session: SessionDep) -> User | None:
    """未登录或会话失效时返回 None；数据库故障仍然报 503，不会当作未登录。"""
    if not request.cookies.get(SESSION_COOKIE_NAME):
        return None
    try:
        return get_current_auth(request, session).user
    except HTTPException as exc:
        if exc.status_code == 401:
            return None
        raise


def require_reader(*sections: str) -> Callable[..., None]:
    """登录用户始终可读；未登录访客只有在任一指定栏目公开时可读。"""

    def dependency(
        session: SessionDep,
        user: Annotated[User | None, Depends(get_optional_user)],
    ) -> None:
        if user is None and open_sections(session).isdisjoint(sections):
            raise api_error(401, "AUTH_REQUIRED", "请先登录")

    return dependency
