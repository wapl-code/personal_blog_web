from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.api.params import PageParam, PageSizeParam
from app.db.session import SessionDep
from app.schemas.moments import MomentListResponse
from app.services.moments import (
    list_moments,
    to_moment_summary,
)

router = APIRouter(
    prefix="/moments",
    tags=["动态"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=MomentListResponse)
def get_moments(
    session: SessionDep,
    page: PageParam = 1,
    page_size: PageSizeParam = 10,
) -> MomentListResponse:
    items, total = list_moments(session, page, page_size)
    return MomentListResponse(
        items=[to_moment_summary(moment) for moment in items],
        total=total,
        page=page,
        page_size=page_size,
    )
