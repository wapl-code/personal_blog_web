from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_session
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
    session: Annotated[Session, Depends(get_session)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
) -> MomentListResponse:
    items, total = list_moments(session, page, page_size)
    return MomentListResponse(
        items=[to_moment_summary(moment) for moment in items],
        total=total,
        page=page,
        page_size=page_size,
    )
