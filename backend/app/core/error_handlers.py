"""把各类异常统一成 {detail: {code, message}}，且不回显提交内容。"""

import logging
from collections.abc import Mapping, Sequence
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

_FIELD_LABELS = {
    "about_markdown": "关于页面内容",
    "avatar_url": "头像",
    "bio": "个性签名",
    "code": "验证码",
    "content": "内容",
    "content_md": "正文",
    "cover_url": "封面",
    "current_password": "当前密码",
    "demo_url": "演示链接",
    "description_md": "项目说明",
    "display_name": "显示名称",
    "email": "邮箱",
    "expected_media_ids": "图片",
    "expected_updated_at": "版本信息",
    "expected_version": "版本信息",
    "file": "文件",
    "footer_links": "页脚链接",
    "is_active": "启用状态",
    "label": "名称",
    "login_intro": "登录页介绍",
    "media_id": "图片",
    "media_ids": "图片",
    "message_id": "留言编号",
    "moment_id": "动态编号",
    "new_password": "新密码",
    "page": "页码",
    "page_size": "每页数量",
    "password": "密码",
    "period": "时间段",
    "post_id": "文章编号",
    "project_id": "项目编号",
    "public_sections": "公开栏目",
    "published_at": "发布时间",
    "q": "搜索词",
    "reply": "回复",
    "repo_url": "仓库链接",
    "revision_id": "历史版本编号",
    "role": "担任角色",
    "slide_id": "图片编号",
    "slide_ids": "图片顺序",
    "slug": "链接地址",
    "social_links": "社交链接",
    "sort_order": "排序",
    "started_at": "建站时间",
    "status": "状态",
    "status_badges": "状态标签",
    "subtitle": "副标题",
    "summary": "摘要",
    "tag": "标签",
    "tags": "标签",
    "tech_stack": "技术栈",
    "title": "标题",
    "tone": "颜色",
    "url": "链接",
    "user_id": "用户编号",
    "w": "图片宽度",
}
_REQUEST_PARTS = frozenset({"body", "query", "path", "header", "cookie"})
_MAX_MESSAGES = 3
_MAX_FIELDS = 50


def _field_name(error: Mapping[str, Any]) -> str:
    parts = list(error["loc"])
    if error["type"] == "json_invalid":
        return "body"
    if len(parts) > 1 and parts[0] in _REQUEST_PARTS:
        parts = parts[1:]
    name = ".".join(str(part) for part in parts)
    # 字段名也可能来自提交内容，去掉无法编码的字符。
    return name.encode("utf-8", "replace").decode("utf-8")[:200]


def _field_label(location: Sequence[Any]) -> str:
    label = ""
    for part in location[1:]:
        if isinstance(part, int):
            label += f"第 {part + 1} 项" if label else ""
        else:
            label += _FIELD_LABELS.get(part, "")
    return label or "提交内容"


def _problem(error: Mapping[str, Any]) -> str:
    kind = error["type"]
    context = error.get("ctx") or {}
    if kind == "missing":
        return "必须填写"
    if kind == "json_invalid":
        return "不是有效的 JSON"
    if kind == "string_too_short":
        minimum = context.get("min_length", 1)
        return "不能为空" if minimum <= 1 else f"至少需要 {minimum} 个字符"
    if kind == "string_too_long":
        return f"不能超过 {context.get('max_length')} 个字符"
    # 密码使用 SecretStr，长度错误的类型和列表相同。
    unit = "项" if context.get("field_type") in ("List", "Set", "Tuple") else "个字符"
    if kind == "too_long":
        return f"不能超过 {context.get('max_length')} {unit}"
    if kind == "too_short":
        minimum = context.get("min_length", 1)
        return "不能为空" if minimum <= 1 else f"至少需要 {minimum} {unit}"
    if kind == "greater_than_equal":
        return f"不能小于 {context.get('ge')}"
    if kind == "less_than_equal":
        return f"不能大于 {context.get('le')}"
    if kind.startswith("int_"):
        return "必须是整数"
    if kind == "string_type":
        return "必须是文本"
    if kind == "literal_error" or kind.startswith("bool_"):
        return "取值不正确"
    if kind.startswith(("datetime_", "timezone_")):
        return "时间格式不正确"
    if kind == "value_error" and "error" in context:
        # 项目内校验器写的中文说明，不包含提交内容。
        return str(context["error"])
    return "格式不正确"


def _error_response(
    status_code: int,
    code: str,
    message: str,
    headers: Mapping[str, str] | None = None,
    **extra: Any,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"detail": {"code": code, "message": message, **extra}},
        headers=headers,
    )


async def _validation_error(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    fields: list[dict[str, str]] = []
    messages: list[str] = []
    for error in exc.errors()[:_MAX_FIELDS]:
        problem = _problem(error)
        fields.append({"field": _field_name(error), "message": problem})
        message = f"{_field_label(error['loc'])}：{problem}"
        if message not in messages:
            messages.append(message)
    return _error_response(
        422,
        "VALIDATION_ERROR",
        "；".join(messages[:_MAX_MESSAGES]) or "提交内容格式不正确",
        fields=fields,
    )


async def _http_error(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail},
            headers=exc.headers,
        )
    if exc.status_code == 404:
        code, message = "NOT_FOUND", "请求的内容不存在"
    elif exc.status_code == 405:
        code, message = "METHOD_NOT_ALLOWED", "不支持这种请求方式"
    elif exc.status_code >= 500:
        code, message = "SERVICE_UNAVAILABLE", "服务暂不可用"
    else:
        code, message = "BAD_REQUEST", "请求格式不正确"
    # 框架自带的是英文短语；项目里写的中文说明原样保留。
    if isinstance(detail, str) and not detail.isascii():
        message = detail
    return _error_response(exc.status_code, code, message, exc.headers)


async def _data_error(_request: Request, exc: DataError) -> JSONResponse:
    logger.warning("数据库拒绝了提交的数据", exc_info=exc)
    return _error_response(
        400, "INVALID_INPUT", "提交的内容包含无法处理的数据，请检查后重试"
    )


async def _database_error(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.error("数据库操作失败", exc_info=exc)
    return _error_response(503, "SERVICE_UNAVAILABLE", "服务暂不可用")


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(DataError, _data_error)
    app.add_exception_handler(SQLAlchemyError, _database_error)
