from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import HomeSlide, Media
from app.schemas.media import HomeSlideSummary
from app.services.media import MediaNotFound, lock_until_commit


class HomeSlideExists(Exception):
    pass


class HomeSlideOrderInvalid(Exception):
    pass


class HomeSlidesChanged(Exception):
    pass


def _slide_query():
    return select(HomeSlide).options(selectinload(HomeSlide.media))


def _lock_slides(session: Session) -> None:
    # 新增、排序和移除逐个进行，避免顺序重复或改到刚被移除的轮播图。
    lock_until_commit(session, "home_slides")


def list_home_slides(session: Session) -> list[HomeSlide]:
    return list(
        session.scalars(
            _slide_query().order_by(HomeSlide.sort_order.asc(), HomeSlide.id.asc())
        ).all()
    )


def get_home_slide(session: Session, slide_id: int) -> HomeSlide | None:
    return session.scalar(_slide_query().where(HomeSlide.id == slide_id))


def add_home_slide(session: Session, media_id: int) -> HomeSlide:
    _lock_slides(session)
    if session.get(Media, media_id) is None:
        raise MediaNotFound()
    existing = session.scalar(
        select(HomeSlide.id).where(HomeSlide.media_id == media_id)
    )
    if existing is not None:
        raise HomeSlideExists()
    max_order = session.scalar(select(func.max(HomeSlide.sort_order)))
    slide = HomeSlide(
        media_id=media_id,
        sort_order=(max_order + 1) if max_order is not None else 0,
    )
    session.add(slide)
    session.commit()
    return get_home_slide(session, slide.id)


def reorder_home_slides(session: Session, slide_ids: list[int]) -> list[HomeSlide]:
    if len(slide_ids) != len(set(slide_ids)):
        raise HomeSlideOrderInvalid()
    _lock_slides(session)
    slides = list_home_slides(session)
    if set(slide_ids) != {slide.id for slide in slides}:
        raise HomeSlidesChanged()
    by_id = {slide.id: slide for slide in slides}
    for order, slide_id in enumerate(slide_ids):
        by_id[slide_id].sort_order = order
    session.commit()
    return list_home_slides(session)


def remove_home_slide(session: Session, slide_id: int) -> bool:
    """移除轮播图；不存在时返回 False。"""
    _lock_slides(session)
    slide = get_home_slide(session, slide_id)
    if slide is None:
        return False
    session.delete(slide)
    session.commit()
    return True


def to_home_slide_summary(slide: HomeSlide) -> HomeSlideSummary:
    return HomeSlideSummary(
        id=slide.id,
        media_id=slide.media_id,
        sort_order=slide.sort_order,
        original_name=slide.media.original_name,
        content_type=slide.media.content_type,
        size=slide.media.size,
        created_at=slide.media.created_at,
        url=f"/api/media/{slide.media_id}",
    )
