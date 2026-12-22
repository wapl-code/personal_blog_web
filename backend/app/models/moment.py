from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.media import Media


class Moment(Base):
    __tablename__ = "moments"
    __table_args__ = (Index("ix_moments_published_at", "published_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(
        Text, nullable=False, default="", server_default=text("''")
    )
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    images: Mapped[list["MomentImage"]] = relationship(
        back_populates="moment",
        cascade="all, delete-orphan",
        order_by="MomentImage.sort_order",
    )


class MomentImage(Base):
    __tablename__ = "moment_images"
    __table_args__ = (
        UniqueConstraint(
            "moment_id",
            "media_id",
            name="uq_moment_images_moment_media",
        ),
        Index(
            "ix_moment_images_moment_id_sort_order",
            "moment_id",
            "sort_order",
        ),
        Index("ix_moment_images_media_id", "media_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    moment_id: Mapped[int] = mapped_column(
        ForeignKey("moments.id", ondelete="CASCADE"),
        nullable=False,
    )
    media_id: Mapped[int] = mapped_column(
        ForeignKey("media.id", ondelete="RESTRICT"),
        nullable=False,
    )
    sort_order: Mapped[int] = mapped_column(
        nullable=False, default=0, server_default=text("0")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    moment: Mapped[Moment] = relationship(back_populates="images")
    media: Mapped[Media] = relationship()
