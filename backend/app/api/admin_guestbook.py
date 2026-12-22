from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, verify_request_source
from app.core.errors import api_error
from app.db.session import get_session
from app.schemas.guestbook import (
    GuestbookAdminListResponse,
    GuestbookAdminMessage,
    GuestbookAdminUpdate,
    GuestbookStatus,
)
from app.services.guestbook import (
    GuestbookUpdateEmpty,
    delete_message,
    get_message,
    list_admin_messages,
    to_admin_message,
    update_message,
)

router = APIRouter(
    prefix="/admin/guestbook",
    tags=["留言管理"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=GuestbookAdminListResponse)
def get_admin_guestbook(
    session: Annotated[Session, Depends(get_session)],
    status_filter: GuestbookStatus | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
) -> GuestbookAdminListResponse:
    items, total = list_admin_messages(
        session, page, page_size, status_filter
    )
    return GuestbookAdminListResponse(
        items=[to_admin_message(message) for message in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.put("/{message_id}", response_model=GuestbookAdminMessage)
def update_admin_guestbook(
    message_id: int,
    payload: GuestbookAdminUpdate,
    session: Annotated[Session, Depends(get_session)],
) -> GuestbookAdminMessage:
    message = get_message(session, message_id)
    if message is None:
        raise api_error(404, "GUESTBOOK_NOT_FOUND", "留言不存在")
    try:
        updated = update_message(session, message, payload)
    except GuestbookUpdateEmpty as exc:
        raise api_error(
            400, "GUESTBOOK_UPDATE_EMPTY", "请提供要更新的审核状态或回复"
        ) from exc
    return to_admin_message(updated)


@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_guestbook(
    message_id: int,
    session: Annotated[Session, Depends(get_session)],
) -> Response:
    message = get_message(session, message_id)
    if message is None:
        raise api_error(404, "GUESTBOOK_NOT_FOUND", "留言不存在")
    delete_message(session, message)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
