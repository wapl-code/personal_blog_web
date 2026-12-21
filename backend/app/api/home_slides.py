from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_session
from app.schemas.media import HomeSlideListResponse
from app.services.home_slides import list_home_slides, to_home_slide_summary

router = APIRouter(
    prefix="/home-slides",
    tags=["首页"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=HomeSlideListResponse)
def get_home_slides(
    session: Annotated[Session, Depends(get_session)],
) -> HomeSlideListResponse:
    return HomeSlideListResponse(
        items=[to_home_slide_summary(slide) for slide in list_home_slides(session)]
    )
