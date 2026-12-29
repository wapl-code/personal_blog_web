import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from app.schemas.common import CleanText, StrippedText, UtcDatetime, WebUrl

# 允许公开的栏目；其他栏目没有草稿或可见范围字段，因此不能公开。
PublicSection = Literal["posts", "projects", "about"]

LINK_MAX_LENGTH = 500
_SAFE_SCHEMES = frozenset({"http", "https", "mailto", "tel", "tencent"})
_SCHEME_PATTERN = re.compile(r"([a-z][a-z0-9+.-]*):", re.IGNORECASE)
_EMAIL_PATTERN = re.compile(r"[^\s@/:?#]+@[^\s@/:?#]+\.[^\s@/:?#]+")
_DOMAIN_PATTERN = re.compile(
    r"(?:[\w-]+\.)+[^\W\d_][\w-]+(?::\d+)?(?:[/?#]\S*)?"
)
# 浏览器解析协议前会忽略这些字符，检查时也要忽略。
_IGNORED_IN_SCHEME = re.compile(r"[\x00-\x20\x7f]")


def is_safe_link(url: str) -> bool:
    """没有协议或协议在允许范围内；用于过滤 javascript: 等地址。"""
    match = _SCHEME_PATTERN.match(_IGNORED_IN_SCHEME.sub("", url))
    return match is None or match[1].lower() in _SAFE_SCHEMES


def _check_link_length(value: str) -> None:
    if len(value) > LINK_MAX_LENGTH:
        raise ValueError(f"链接不能超过 {LINK_MAX_LENGTH} 个字符")


def _normalize_link(value: str) -> str:
    """把常见的简写补全为可点击的链接，空值表示未配置。"""
    if not value:
        return ""
    # 先限制长度：下面的格式检查遇到超长内容会非常慢。
    _check_link_length(value)
    if value.startswith("//"):
        value = f"https:{value}"
    elif _EMAIL_PATTERN.fullmatch(value):
        value = f"mailto:{value}"
    elif _DOMAIN_PATTERN.fullmatch(value):
        value = f"https://{value}"
    is_path = value.startswith("/") and not value.startswith("/\\")
    if not is_path and not (_SCHEME_PATTERN.match(value) and is_safe_link(value)):
        raise ValueError("链接必须是网址、邮箱、电话链接（tel:）或以 / 开头的站内地址")
    # 补全协议后再检查一次。
    _check_link_length(value)
    return value


class SiteLink(BaseModel):
    """读取用，保持宽松：历史数据不符合新规则时页面仍要能打开。"""

    label: str = ""
    url: str = ""


class SiteLinkInput(BaseModel):
    label: Annotated[StrippedText, Field(max_length=60)] = ""
    url: Annotated[StrippedText, AfterValidator(_normalize_link)] = ""


class SiteBadge(BaseModel):
    label: str = ""
    tone: str = "vue"


class SiteBadgeInput(BaseModel):
    label: Annotated[StrippedText, Field(max_length=40)] = ""
    tone: Annotated[StrippedText, Field(max_length=20)] = "vue"


class SiteSettingsUpdate(BaseModel):
    title: Annotated[CleanText, Field(min_length=1, max_length=100)]
    subtitle: Annotated[StrippedText, Field(max_length=150)] = ""
    display_name: Annotated[CleanText, Field(min_length=1, max_length=80)]
    bio: Annotated[StrippedText, Field(max_length=200)] = ""
    avatar_url: WebUrl = None
    started_at: UtcDatetime | None = None
    social_links: list[SiteLinkInput] = Field(default_factory=list, max_length=12)
    footer_links: list[SiteLinkInput] = Field(default_factory=list, max_length=8)
    status_badges: list[SiteBadgeInput] = Field(default_factory=list, max_length=8)
    about_markdown: Annotated[CleanText, Field(max_length=20000)] = ""
    # 旧客户端不会提交以下两项，未提交时保留原值。
    login_intro: Annotated[StrippedText, Field(max_length=300)] | None = None
    public_sections: list[PublicSection] | None = Field(default=None, max_length=10)
    # 设置页读到的 version；传入后与当前内容不一致就拒绝保存。
    expected_version: CleanText | None = None


class SiteSettings(BaseModel):
    title: str
    subtitle: str
    display_name: str
    bio: str
    avatar_url: str
    started_at: datetime
    social_links: list[SiteLink]
    footer_links: list[SiteLink]
    status_badges: list[SiteBadge]
    about_markdown: str
    login_intro: str
    public_sections: list[str]
    # 以上内容的摘要，内容不变时保持不变。
    version: str = ""


class PublicSiteInfo(BaseModel):
    """登录前也能读取的最小信息。"""

    title: str
    display_name: str
    login_intro: str
    public_sections: list[str]
    registration_enabled: bool
