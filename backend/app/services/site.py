import hashlib
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Site
from app.schemas.site import (
    PublicSiteInfo,
    SiteBadge,
    SiteLink,
    SiteSettings,
    SiteSettingsUpdate,
    is_safe_link,
)
from app.services.reading import normalize_sections

DEFAULT_STARTED_AT = datetime(2026, 12, 19, 14, 33, 41, tzinfo=UTC)
DEFAULT_TITLE = "wapl 的小站"
DEFAULT_AVATAR_URL = "/avatar.jpg"
DEFAULT_DISPLAY_NAME = "wapl"
DEFAULT_BIO = "一个穷逼"
DEFAULT_SOCIAL_LINKS = [
    {"label": "GitHub", "url": ""},
    {"label": "Gitee", "url": ""},
    {"label": "邮箱", "url": ""},
    {"label": "QQ", "url": ""},
]
DEFAULT_STATUS_BADGES = [
    {"label": "Vue 3", "tone": "vue"},
    {"label": "FastAPI", "tone": "api"},
    {"label": "PostgreSQL", "tone": "db"},
]
DEFAULT_ABOUT_MARKDOWN = (
    "这里是关于页面。\n\n"
    "你可以在后台的「站点设置」中填写个人介绍、联系方式和社交链接。"
)


class SiteStale(Exception):
    pass


def _items(value: object, default: list[dict]) -> list[dict]:
    """未设置时使用默认值；忽略无法识别的历史数据。"""
    if value is None:
        return default
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _text(item: dict, key: str) -> str:
    value = item.get(key)
    return value if isinstance(value, str) else ""


def _links(value: object, default: list[dict]) -> list[SiteLink]:
    """不安全的历史链接按未配置处理，不影响其余设置的读取。"""
    links = []
    for item in _items(value, default):
        url = _text(item, "url")
        links.append(
            SiteLink(label=_text(item, "label"), url=url if is_safe_link(url) else "")
        )
    return links


def _with_version(settings: SiteSettings) -> SiteSettings:
    content = settings.model_dump_json(exclude={"version"})
    version = hashlib.sha256(content.encode()).hexdigest()
    return settings.model_copy(update={"version": version})


def site_settings_from_model(site: Site) -> SiteSettings:
    return _with_version(
        SiteSettings(
            title=site.title or DEFAULT_TITLE,
            subtitle=site.subtitle or "",
            display_name=site.display_name or DEFAULT_DISPLAY_NAME,
            bio=site.bio if site.bio is not None else DEFAULT_BIO,
            avatar_url=site.avatar_url or DEFAULT_AVATAR_URL,
            started_at=site.started_at or DEFAULT_STARTED_AT,
            social_links=_links(site.social_links, DEFAULT_SOCIAL_LINKS),
            footer_links=_links(site.footer_links, []),
            status_badges=[
                SiteBadge(label=_text(item, "label"), tone=_text(item, "tone") or "vue")
                for item in _items(site.status_badges, DEFAULT_STATUS_BADGES)
            ],
            about_markdown=(
                site.about_markdown
                if site.about_markdown is not None
                else DEFAULT_ABOUT_MARKDOWN
            ),
            login_intro=site.login_intro or "",
            public_sections=normalize_sections(site.public_sections),
        )
    )


def anonymous_site_settings(site: Site) -> SiteSettings:
    """未登录访客看到的设置：「关于」没有公开时不包含个人介绍和社交链接。"""
    settings = site_settings_from_model(site)
    if "about" in settings.public_sections:
        return settings
    return _with_version(
        settings.model_copy(update={"about_markdown": "", "social_links": []})
    )


def public_site_info(site: Site, *, registration_enabled: bool) -> PublicSiteInfo:
    settings = site_settings_from_model(site)
    return PublicSiteInfo(
        title=settings.title,
        display_name=settings.display_name,
        login_intro=settings.login_intro,
        public_sections=settings.public_sections,
        registration_enabled=registration_enabled,
    )


def update_site_settings(
    session: Session, site: Site, payload: SiteSettingsUpdate
) -> Site:
    # 锁定后重新读取，避免两个页面同时保存时都通过版本检查。
    session.refresh(site, with_for_update=True)
    if (
        payload.expected_version is not None
        and payload.expected_version != site_settings_from_model(site).version
    ):
        raise SiteStale()
    site.title = payload.title.strip() or site.title
    site.subtitle = payload.subtitle
    site.display_name = payload.display_name.strip() or site.display_name
    site.bio = payload.bio
    site.avatar_url = payload.avatar_url or DEFAULT_AVATAR_URL
    site.started_at = payload.started_at or DEFAULT_STARTED_AT
    site.social_links = [
        link.model_dump() for link in payload.social_links if link.label or link.url
    ]
    site.footer_links = [link.model_dump() for link in payload.footer_links if link.label]
    site.status_badges = [
        {"label": badge.label, "tone": badge.tone or "vue"}
        for badge in payload.status_badges
        if badge.label
    ]
    site.about_markdown = payload.about_markdown
    if "login_intro" in payload.model_fields_set:
        site.login_intro = payload.login_intro or None
    if payload.public_sections is not None:
        site.public_sections = normalize_sections(payload.public_sections)
    session.commit()
    session.refresh(site)
    return site
