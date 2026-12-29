"""多个资源共用的输入类型。

只用于写入（*Upsert / *Update / *Create）。读取用的响应模型要保持宽松，
否则历史数据一旦不满足新规则，就会让原本正常的页面返回 500。
"""

import re
from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import AfterValidator, BeforeValidator, Field

MAX_DB_INT = 2_147_483_647
MARKDOWN_MAX_LENGTH = 200_000

_SLUG_PATTERN = re.compile(r"^[\w-]+$")
_MIN_YEAR = 1970
_MAX_YEAR = 2100


def _clean_text(value: Any) -> Any:
    """去掉 PostgreSQL 无法保存的 NUL，并拒绝无法编码的孤立代理字符。"""
    if not isinstance(value, str):
        return value
    value = value.replace("\x00", "")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("内容包含无法识别的字符") from exc
    return value


def _strip(value: str) -> str:
    return value.strip()


def _require_text(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("不能为空")
    return value


def _normalize_slug(value: str) -> str:
    value = value.strip().lower()
    if not _SLUG_PATTERN.fullmatch(value):
        raise ValueError("地址只能包含文字、数字、连字符和下划线")
    return value


def _normalize_web_url(value: str | None) -> str | None:
    """允许 http(s) 链接和站内绝对路径；空字符串视为未填写。"""
    value = (value or "").strip()
    if not value:
        return None
    if value.lower().startswith(("http://", "https://")):
        return value
    if value.startswith("/") and not value.startswith(("//", "/\\")):
        return value
    raise ValueError("链接必须以 http://、https:// 或 / 开头")


def _normalize_datetime(value: datetime) -> datetime:
    value = value.replace(tzinfo=UTC) if value.tzinfo is None else value
    try:
        value = value.astimezone(UTC)
    except OverflowError as exc:
        raise ValueError("时间超出允许范围") from exc
    if not _MIN_YEAR <= value.year <= _MAX_YEAR:
        raise ValueError(f"时间必须在 {_MIN_YEAR} 到 {_MAX_YEAR} 年之间")
    return value


CleanText = Annotated[str, BeforeValidator(_clean_text)]
StrippedText = Annotated[CleanText, AfterValidator(_strip)]
Title = Annotated[
    CleanText, Field(min_length=1, max_length=200), AfterValidator(_require_text)
]
Slug = Annotated[
    CleanText, Field(min_length=1, max_length=200), AfterValidator(_normalize_slug)
]
Summary = Annotated[StrippedText, Field(max_length=500)]
Markdown = Annotated[CleanText, Field(max_length=MARKDOWN_MAX_LENGTH)]
WebUrl = Annotated[
    Annotated[str, Field(max_length=500)] | None,
    BeforeValidator(_clean_text),
    AfterValidator(_normalize_web_url),
]
UtcDatetime = Annotated[datetime, AfterValidator(_normalize_datetime)]
DbInt = Annotated[int, Field(ge=1, le=MAX_DB_INT)]
