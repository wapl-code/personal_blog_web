from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_request_source
from app.core.errors import api_error
from app.db.session import get_session
from app.models import User
from app.schemas.guestbook import (
    GuestbookCreate,
    GuestbookListResponse,
    GuestbookMessageSummary,
)
from app.services.guestbook import (
    GuestbookEmpty,
    create_message,
    list_public_messages,
    to_message_summary,
)

router = APIRouter(
    prefix="/guestbook",
    tags=["留言板"],
    dependencies=[Depends(get_current_user), Depends(verify_request_source)],
)


@router.get("", response_model=GuestbookListResponse)
def get_guestbook_messages(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
) -> GuestbookListResponse:
    items, total = list_public_messages(
        session, current_user.id, page, page_size
    )
    return GuestbookListResponse(
        items=[to_message_summary(message) for message in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=GuestbookMessageSummary,
    status_code=status.HTTP_201_CREATED,
)
def create_guestbook_message(
    payload: GuestbookCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> GuestbookMessageSummary:
    try:
        message = create_message(session, current_user.id, payload.content)
    except GuestbookEmpty as exc:
        raise api_error(400, "GUESTBOOK_EMPTY", "留言内容不能为空") from exc
    return to_message_summary(message)
