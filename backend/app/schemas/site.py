from datetime import datetime

from pydantic import BaseModel, Field


class SiteLink(BaseModel):
    label: str = Field(default="", max_length=60)
    url: str = Field(default="", max_length=500)


class SiteBadge(BaseModel):
    label: str = Field(default="", max_length=40)
    tone: str = Field(default="vue", max_length=20)


class SiteSettingsUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    subtitle: str = Field(default="", max_length=150)
    display_name: str = Field(min_length=1, max_length=80)
    bio: str = Field(default="", max_length=200)
    avatar_url: str = Field(default="", max_length=500)
    started_at: datetime | None = None
    social_links: list[SiteLink] = Field(default_factory=list, max_length=12)
    footer_links: list[SiteLink] = Field(default_factory=list, max_length=8)
    status_badges: list[SiteBadge] = Field(default_factory=list, max_length=8)
    about_markdown: str = Field(default="", max_length=20000)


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
