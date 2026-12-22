from datetime import datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Site(Base):
    __tablename__ = "site"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    title: Mapped[str] = mapped_column(String(100))
    subtitle: Mapped[str] = mapped_column(String(150))
    display_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    bio: Mapped[str | None] = mapped_column(String(200), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    social_links: Mapped[list[dict] | None] = mapped_column(
        JSONB, nullable=True
    )
    footer_links: Mapped[list[dict] | None] = mapped_column(
        JSONB, nullable=True
    )
    status_badges: Mapped[list[dict] | None] = mapped_column(
        JSONB, nullable=True
    )
    about_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
