from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Media, Moment, MomentImage
from app.schemas.moments import (
    MomentImageSummary,
    MomentSummary,
    MomentUpsert,
)

MAX_MOMENT_IMAGES = 9


class MomentEmpty(Exception):
    pass


class MomentImageLimitExceeded(Exception):
    pass


class MomentImageDuplicate(Exception):
    pass


class MomentMediaNotFound(Exception):
    pass


class MomentStale(Exception):
    pass


def _moment_query():
    return select(Moment).options(
        selectinload(Moment.images).selectinload(MomentImage.media)
    )


def _validate_moment(session: Session, data: MomentUpsert) -> None:
    if not data.content and not data.media_ids:
        raise MomentEmpty()
    if len(data.media_ids) > MAX_MOMENT_IMAGES:
        raise MomentImageLimitExceeded()
    if len(data.media_ids) != len(set(data.media_ids)):
        raise MomentImageDuplicate()
    if data.media_ids:
        count = (
            session.scalar(
                select(func.count(Media.id)).where(
                    Media.id.in_(data.media_ids)
                )
            )
            or 0
        )
        if count != len(data.media_ids):
            raise MomentMediaNotFound()


def _moment_images(media_ids: list[int]) -> list[MomentImage]:
    return [
        MomentImage(media_id=media_id, sort_order=order)
        for order, media_id in enumerate(media_ids)
    ]


def get_moment(
    session: Session, moment_id: int, *, for_update: bool = False
) -> Moment | None:
    query = _moment_query().where(Moment.id == moment_id)
    if for_update:
        query = query.with_for_update()
    return session.scalar(query)


def create_moment(session: Session, data: MomentUpsert) -> Moment:
    _validate_moment(session, data)
    moment = Moment(
        content=data.content,
        published_at=data.published_at or datetime.now(UTC),
    )
    moment.images = _moment_images(data.media_ids)
    session.add(moment)
    session.commit()
    return get_moment(session, moment.id)


def update_moment(
    session: Session, moment: Moment, data: MomentUpsert
) -> Moment:
    """moment 要用 get_moment(..., for_update=True) 取得，版本比较才可靠。"""
    if (
        data.expected_updated_at is not None
        and data.expected_updated_at != moment.updated_at
    ):
        raise MomentStale()
    _validate_moment(session, data)
    moment.content = data.content
    if data.published_at is not None:
        moment.published_at = data.published_at
    moment.updated_at = func.clock_timestamp()
    moment.images.clear()
    session.flush()
    moment.images = _moment_images(data.media_ids)
    session.commit()
    return get_moment(session, moment.id)


def delete_moment(session: Session, moment: Moment) -> None:
    session.delete(moment)
    session.commit()


def list_moments(
    session: Session, page: int, page_size: int, *, include_future: bool = False
) -> tuple[list[Moment], int]:
    """发布时间在未来的动态到点后才对读者可见，后台始终列出全部。"""
    conditions = [] if include_future else [Moment.published_at <= datetime.now(UTC)]
    total = (
        session.scalar(select(func.count()).select_from(Moment).where(*conditions))
        or 0
    )
    items = session.scalars(
        _moment_query()
        .where(*conditions)
        .order_by(Moment.published_at.desc(), Moment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def to_moment_summary(moment: Moment) -> MomentSummary:
    images = sorted(moment.images, key=lambda image: (image.sort_order, image.id))
    return MomentSummary(
        id=moment.id,
        content=moment.content,
        published_at=moment.published_at,
        created_at=moment.created_at,
        updated_at=moment.updated_at,
        images=[
            MomentImageSummary(
                id=image.id,
                media_id=image.media_id,
                sort_order=image.sort_order,
                original_name=image.media.original_name,
                content_type=image.media.content_type,
                size=image.media.size,
                created_at=image.media.created_at,
                url=f"/api/media/{image.media_id}",
            )
            for image in images
        ],
    )
