from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Site
from app.schemas.site import SiteBadge, SiteLink, SiteSettings, SiteSettingsUpdate

DEFAULT_STARTED_AT = datetime(2026, 12, 19, 14, 33, 41, tzinfo=UTC)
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


def _fallback_links(value: list[dict] | None, default: list[dict]) -> list[dict]:
    if value is not None:
        return value
    return [dict(item) for item in default]


def site_settings_from_model(site: Site) -> SiteSettings:
    return SiteSettings(
        title=site.title or "wapl 的小站",
        subtitle=site.subtitle or "",
        display_name=site.display_name or DEFAULT_DISPLAY_NAME,
        bio=site.bio if site.bio is not None else DEFAULT_BIO,
        avatar_url=site.avatar_url or DEFAULT_AVATAR_URL,
        started_at=site.started_at or DEFAULT_STARTED_AT,
        social_links=[
            SiteLink(**item) for item in _fallback_links(site.social_links, DEFAULT_SOCIAL_LINKS)
        ],
        footer_links=[
            SiteLink(**item) for item in _fallback_links(site.footer_links, [])
        ],
        status_badges=[
            SiteBadge(**item)
            for item in _fallback_links(site.status_badges, DEFAULT_STATUS_BADGES)
        ],
        about_markdown=(
            site.about_markdown
            if site.about_markdown is not None
            else DEFAULT_ABOUT_MARKDOWN
        ),
    )


def update_site_settings(
    session: Session, site: Site, payload: SiteSettingsUpdate
) -> Site:
    site.title = payload.title.strip() or site.title
    site.subtitle = payload.subtitle.strip()
    site.display_name = payload.display_name.strip() or site.display_name
    site.bio = payload.bio.strip()
    site.avatar_url = payload.avatar_url.strip() or DEFAULT_AVATAR_URL
    site.started_at = payload.started_at or DEFAULT_STARTED_AT
    site.social_links = [
        {"label": link.label.strip(), "url": link.url.strip()}
        for link in payload.social_links
        if link.label.strip() or link.url.strip()
    ]
    site.footer_links = [
        {"label": link.label.strip(), "url": link.url.strip()}
        for link in payload.footer_links
        if link.label.strip()
    ]
    site.status_badges = [
        {"label": badge.label.strip(), "tone": badge.tone.strip() or "vue"}
        for badge in payload.status_badges
        if badge.label.strip()
    ]
    site.about_markdown = payload.about_markdown
    session.commit()
    session.refresh(site)
    return site
