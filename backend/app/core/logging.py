"""应用日志：统一格式和请求编号，并避免把个人数据写进日志。"""

import logging
import sys
from contextvars import ContextVar
from traceback import format_tb
from types import TracebackType

from fastapi.exceptions import ResponseValidationError
from psycopg import Error as PsycopgError
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s [%(request_id)s] %(message)s"
_HANDLER_NAME = "wapl-app"


def _describe_database_error(exc: PsycopgError) -> str:
    """只取错误码和约束名；DETAIL 里可能带有邮箱等实际数据。"""
    if exc.sqlstate is None:
        return f"{type(exc).__name__}: {exc}"
    parts = [f"sqlstate={exc.sqlstate}"]
    if exc.diag.constraint_name:
        parts.append(f"constraint={exc.diag.constraint_name}")
    # 22 类是数据错误，主消息会引用提交的内容。
    if exc.diag.message_primary and not exc.sqlstate.startswith("22"):
        parts.append(exc.diag.message_primary)
    return f"{type(exc).__name__}: {'; '.join(parts)}"


def describe_exception(exc: BaseException) -> str:
    """返回可以写进日志的异常说明，不包含提交内容。"""
    name = type(exc).__name__
    if isinstance(exc, DBAPIError):
        original = exc.orig
        if isinstance(original, PsycopgError):
            return f"{name} <- {_describe_database_error(original)}"
        return f"{name} <- {type(original).__name__}"
    if isinstance(exc, PsycopgError):
        return _describe_database_error(exc)
    if isinstance(exc, (ValidationError, ResponseValidationError)):
        problems = ", ".join(
            f"{'.'.join(str(part) for part in item['loc'])}={item['type']}"
            for item in exc.errors()[:5]
        )
        return f"{name}: {problems}"
    return f"{name}: {exc}"


class SafeFormatter(logging.Formatter):
    """保留完整调用栈，但异常文字经过 describe_exception 处理。"""

    def formatException(
        self,
        ei: tuple[type[BaseException], BaseException, TracebackType | None]
        | tuple[None, None, None],
    ) -> str:
        chain: list[BaseException] = []
        current = ei[1]
        while current is not None and all(current is not seen for seen in chain):
            chain.append(current)
            if current.__cause__ is not None or current.__suppress_context__:
                current = current.__cause__
            else:
                current = current.__context__
        return "\n\n".join(
            "".join(format_tb(exc.__traceback__)) + describe_exception(exc)
            for exc in reversed(chain)
        )


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


def setup_logging(level: str) -> None:
    """可重复调用；只替换自己的处理器，不影响外部已安装的处理器。"""
    root = logging.getLogger()
    for existing in list(root.handlers):
        if existing.get_name() == _HANDLER_NAME:
            root.removeHandler(existing)
    handler = logging.StreamHandler(sys.stderr)
    handler.set_name(_HANDLER_NAME)
    handler.setFormatter(SafeFormatter(_LOG_FORMAT))
    handler.addFilter(RequestIdFilter())
    root.addHandler(handler)
    logging.getLogger("app").setLevel(level)

    # uvicorn 的启动与错误信息也使用同一格式。
    for name in ("uvicorn", "uvicorn.error"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True
    # 自带的访问日志包含客户端 IP 和查询参数，由 RequestLogMiddleware 代替。
    access = logging.getLogger("uvicorn.access")
    access.handlers.clear()
    access.propagate = False
