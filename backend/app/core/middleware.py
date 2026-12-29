"""请求编号、耗时日志和未处理异常的兜底响应。"""

import logging
import re
from time import perf_counter
from urllib.parse import quote
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logging import request_id_var

logger = logging.getLogger("app.request")

SLOW_REQUEST_MS = 1000
# 健康检查会被频繁轮询，只在 DEBUG 级别记录。
_QUIET_PATHS = frozenset({"/api/health", "/api/ready"})
_REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9-]{8,64}")


def _log_path(scope: Scope) -> str:
    # 不记录查询参数；重新编码可以避免路径中的换行伪造日志。
    return quote(scope["path"], safe="/", errors="replace")


def _log_request(scope: Scope, status_code: int, started_at: float) -> None:
    duration_ms = (perf_counter() - started_at) * 1000
    if duration_ms >= SLOW_REQUEST_MS:
        level = logging.WARNING
    elif scope["path"] in _QUIET_PATHS:
        level = logging.DEBUG
    else:
        level = logging.INFO
    logger.log(
        level,
        "%s %s %s %.0fms",
        scope["method"],
        _log_path(scope),
        status_code,
        duration_ms,
    )


class RequestLogMiddleware:
    """纯 ASGI 实现，不缓冲响应体，也不影响后台任务。"""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = Headers(scope=scope).get("x-request-id", "")
        request_id = (
            incoming if _REQUEST_ID_PATTERN.fullmatch(incoming) else uuid4().hex[:16]
        )
        token = request_id_var.set(request_id)
        started_at = perf_counter()
        response_started = False

        async def send_with_id(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
                _log_request(scope, message["status"], started_at)
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            logger.exception("请求处理出错 %s %s", scope["method"], _log_path(scope))
            if response_started:
                # 响应已经开始发送，只能中断连接。
                raise
            response = JSONResponse(
                status_code=500,
                content={
                    "detail": {
                        "code": "INTERNAL_ERROR",
                        "message": "服务器内部错误，请稍后重试",
                    }
                },
            )
            await response(scope, receive, send_with_id)
        finally:
            request_id_var.reset(token)
