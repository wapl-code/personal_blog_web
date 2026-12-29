from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_optional_user, require_reader
from app.db.session import SessionDep
from app.models import User
from app.schemas.media import HomeSlideListResponse
from app.services.home_slides import list_home_slides, to_home_slide_summary

router = APIRouter(
    prefix="/home-slides",
    tags=["首页"],
    dependencies=[Depends(require_reader("posts", "projects", "about"))],
)


@router.get("", response_model=HomeSlideListResponse)
def get_home_slides(
    session: SessionDep,
    user: Annotated[User | None, Depends(get_optional_user)],
) -> HomeSlideListResponse:
    items = [to_home_slide_summary(slide) for slide in list_home_slides(session)]
    if user is None:
        # 原始文件名可能带有个人信息，不提供给未登录访客。
        for item in items:
            item.original_name = ""
    return HomeSlideListResponse(items=items)
