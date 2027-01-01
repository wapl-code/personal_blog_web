from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, status

from app.api.deps import (
    get_current_user,
    get_email_sender,
    get_settings,
    verify_request_source,
)
from app.api.notifications import notify_new_message
from app.api.params import PageParam, PageSizeParam
from app.api.rate_limits import enforce_rate_limit
from app.core.config import Settings
from app.core.errors import api_error
from app.db.session import SessionDep
from app.models import User
from app.schemas.guestbook import (
    GuestbookCreate,
    GuestbookListResponse,
    GuestbookMessageSummary,
)
from app.services.email import SmtpEmailSender
from app.services.guestbook import (
    create_message,
    list_public_messages,
    to_message_summary,
)

# 每个用户 10 分钟最多 5 条、每天最多 30 条，避免待审核列表被刷满。
POST_LIMITS = (
    ("guestbook_post_10m", 5, 600),
    ("guestbook_post_day", 30, 86400),
)

router = APIRouter(
    prefix="/guestbook",
    tags=["留言板"],
    dependencies=[Depends(get_current_user), Depends(verify_request_source)],
)


@router.get("", response_model=GuestbookListResponse)
def get_guestbook_messages(
    current_user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
    page: PageParam = 1,
    page_size: PageSizeParam = 10,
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
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
    sender: Annotated[SmtpEmailSender, Depends(get_email_sender)],
    background: BackgroundTasks,
) -> GuestbookMessageSummary:
    user_id = current_user.id
    if not payload.content:
        raise api_error(400, "GUESTBOOK_EMPTY", "留言内容不能为空")
    for action, limit, window_seconds in POST_LIMITS:
        enforce_rate_limit(
            session,
            action=action,
            identifier=str(user_id),
            limit=limit,
            window_seconds=window_seconds,
        )
    message = create_message(session, user_id, payload.content)
    summary = to_message_summary(message)
    notify_new_message(background, session, settings, sender, message)
    return summary
