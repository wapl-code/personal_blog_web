from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import Media, PhotoWallItem
from app.schemas.photo_wall import PhotoWallItemSummary
from app.services.media import lock_until_commit

MAX_PHOTO_WALL_ITEMS = 36


class PhotoWallLimitExceeded(Exception):
    pass


class PhotoWallOrderInvalid(Exception):
    pass


class PhotoWallMediaNotFound(Exception):
    pass


class PhotoWallStale(Exception):
    pass


class PhotoWallConflict(Exception):
    pass


def _photo_wall_query():
    return select(PhotoWallItem).options(selectinload(PhotoWallItem.media))


def list_photo_wall(session: Session) -> list[PhotoWallItem]:
    return list(
        session.scalars(
            _photo_wall_query().order_by(
                PhotoWallItem.sort_order.asc(), PhotoWallItem.id.asc()
            )
        ).all()
    )


def replace_photo_wall(
    session: Session,
    media_ids: list[int],
    expected_media_ids: list[int] | None = None,
) -> list[PhotoWallItem]:
    if len(media_ids) > MAX_PHOTO_WALL_ITEMS:
        raise PhotoWallLimitExceeded()
    if len(media_ids) != len(set(media_ids)):
        raise PhotoWallOrderInvalid()
    # 保存会先清空再写入，必须逐个进行，版本比较也才可靠。
    lock_until_commit(session, "photo_wall")
    if expected_media_ids is not None:
        current = session.scalars(
            select(PhotoWallItem.media_id).order_by(
                PhotoWallItem.sort_order.asc(), PhotoWallItem.id.asc()
            )
        ).all()
        if list(current) != expected_media_ids:
            raise PhotoWallStale()
    if media_ids:
        distinct_count = session.scalar(
            select(func.count(Media.id)).where(Media.id.in_(media_ids))
        )
        if distinct_count != len(media_ids):
            raise PhotoWallMediaNotFound()
    try:
        session.execute(delete(PhotoWallItem))
        session.add_all(
            [
                PhotoWallItem(media_id=media_id, sort_order=order)
                for order, media_id in enumerate(media_ids)
            ]
        )
        session.commit()
    except IntegrityError as exc:
        # 检查之后有图片刚好被删除。
        session.rollback()
        raise PhotoWallConflict() from exc
    return list_photo_wall(session)


def to_photo_wall_summary(item: PhotoWallItem) -> PhotoWallItemSummary:
    return PhotoWallItemSummary(
        id=item.id,
        media_id=item.media_id,
        sort_order=item.sort_order,
        original_name=item.media.original_name,
        content_type=item.media.content_type,
        size=item.media.size,
        created_at=item.media.created_at,
        url=f"/api/media/{item.media_id}",
    )
