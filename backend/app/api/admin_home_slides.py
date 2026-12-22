from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, verify_request_source
from app.core.errors import api_error
from app.db.session import get_session
from app.schemas.media import (
    HomeSlideCreate,
    HomeSlideListResponse,
    HomeSlideOrderUpdate,
    HomeSlideSummary,
)
from app.services.home_slides import (
    HomeSlideExists,
    HomeSlideOrderInvalid,
    add_home_slide,
    get_home_slide,
    list_home_slides,
    remove_home_slide,
    reorder_home_slides,
    to_home_slide_summary,
)
from app.services.media import MediaNotFound

router = APIRouter(
    prefix="/admin/home-slides",
    tags=["首页图库"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=HomeSlideListResponse)
def get_admin_home_slides(
    session: Annotated[Session, Depends(get_session)],
) -> HomeSlideListResponse:
    return HomeSlideListResponse(
        items=[to_home_slide_summary(slide) for slide in list_home_slides(session)]
    )


@router.post(
    "",
    response_model=HomeSlideSummary,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_home_slide(
    payload: HomeSlideCreate,
    session: Annotated[Session, Depends(get_session)],
) -> HomeSlideSummary:
    try:
        slide = add_home_slide(session, payload.media_id)
    except MediaNotFound as exc:
        raise api_error(404, "MEDIA_NOT_FOUND", "图片不存在") from exc
    except HomeSlideExists as exc:
        raise api_error(409, "HOME_SLIDE_EXISTS", "这张图片已经在首页轮播中") from exc
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "HOME_SLIDE_CONFLICT", "首页轮播保存冲突，请重试") from exc
    return to_home_slide_summary(slide)


@router.put("/order", response_model=HomeSlideListResponse)
def update_admin_home_slide_order(
    payload: HomeSlideOrderUpdate,
    session: Annotated[Session, Depends(get_session)],
) -> HomeSlideListResponse:
    try:
        slides = reorder_home_slides(session, payload.slide_ids)
    except HomeSlideOrderInvalid as exc:
        raise api_error(
            400, "HOME_SLIDE_ORDER_INVALID", "轮播图排序数据不正确"
        ) from exc
    return HomeSlideListResponse(
        items=[to_home_slide_summary(slide) for slide in slides]
    )


@router.delete("/{slide_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_home_slide(
    slide_id: int,
    session: Annotated[Session, Depends(get_session)],
) -> Response:
    slide = get_home_slide(session, slide_id)
    if slide is None:
        raise api_error(404, "HOME_SLIDE_NOT_FOUND", "轮播图不存在")
    remove_home_slide(session, slide)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
