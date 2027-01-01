from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse

from app.api.deps import (
    get_current_auth,
    get_current_user,
    get_email_sender,
    get_settings,
    verify_request_source,
)
from app.api.notifications import notify_new_message
from app.api.params import DbId, PageParam, PageSizeParam
from app.api.rate_limits import enforce_rate_limit
from app.core.config import Settings
from app.core.errors import api_error
from app.db.session import SessionDep
from app.models import User
from app.schemas.account import AccountPasswordChange, AccountProfileUpdate
from app.schemas.auth import UserResponse
from app.schemas.guestbook import (
    GuestbookCreate,
    GuestbookListResponse,
    GuestbookMessageSummary,
)
from app.services.account import (
    AccountNameEmpty,
    AvatarNotFound,
    AvatarPixelsTooLarge,
    AvatarTooLarge,
    AvatarTypeInvalid,
    InvalidCurrentPassword,
    PasswordUnchanged,
    avatar_file_path,
    avatar_media_type,
    change_password,
    remove_avatar,
    save_avatar,
    update_display_name,
)
from app.services.auth import AuthenticatedSession
from app.services.email import SmtpEmailSender
from app.services.guestbook import (
    GuestbookEmpty,
    delete_message,
    get_own_message,
    list_own_messages,
    to_message_summary,
    update_own_message,
)
from app.services.rate_limit import release_rate_limit

AVATAR_UPLOAD_LIMIT = 20
AVATAR_UPLOAD_WINDOW_SECONDS = 60 * 60
PASSWORD_CHANGE_LIMIT = 5
PASSWORD_CHANGE_WINDOW_SECONDS = 15 * 60

router = APIRouter(
    prefix="/account",
    tags=["账号"],
    dependencies=[Depends(get_current_user), Depends(verify_request_source)],
)


@router.put("/profile", response_model=UserResponse)
def update_profile(
    payload: AccountProfileUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
) -> UserResponse:
    try:
        user = update_display_name(
            session, current_user, payload.display_name
        )
    except AccountNameEmpty as exc:
        raise api_error(400, "ACCOUNT_NAME_EMPTY", "显示名称不能为空") from exc
    return UserResponse.model_validate(user)


@router.post("/avatar", response_model=UserResponse)
def upload_avatar(
    file: Annotated[UploadFile, File(...)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> UserResponse:
    enforce_rate_limit(
        session,
        action="avatar_upload",
        identifier=str(current_user.id),
        limit=AVATAR_UPLOAD_LIMIT,
        window_seconds=AVATAR_UPLOAD_WINDOW_SECONDS,
    )
    data = file.file.read(settings.max_upload_bytes + 1)
    try:
        user = save_avatar(session, settings, current_user, data)
    except AvatarTooLarge as exc:
        raise api_error(413, "AVATAR_TOO_LARGE", "头像过大，请压缩后重试") from exc
    except AvatarPixelsTooLarge as exc:
        raise api_error(
            413, "AVATAR_TOO_LARGE", "图片尺寸过大，请缩小后重试"
        ) from exc
    except AvatarTypeInvalid as exc:
        raise api_error(
            415,
            "AVATAR_TYPE_INVALID",
            "图片无法识别或已损坏，只支持 JPG、PNG、WebP、GIF",
        ) from exc
    return UserResponse.model_validate(user)


@router.delete("/avatar", response_model=UserResponse)
def delete_avatar(
    current_user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> UserResponse:
    user = remove_avatar(session, settings, current_user)
    return UserResponse.model_validate(user)


@router.get("/avatar/{user_id}")
def get_avatar(
    user_id: DbId,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
    v: str | None = None,
) -> FileResponse:
    user = session.get(User, user_id)
    if user is None:
        raise api_error(404, "AVATAR_NOT_FOUND", "头像不存在")
    if v is not None and v != user.avatar_stored_name:
        raise api_error(404, "AVATAR_NOT_FOUND", "头像不存在")
    try:
        path = avatar_file_path(settings, user)
    except AvatarNotFound as exc:
        raise api_error(404, "AVATAR_NOT_FOUND", "头像不存在") from exc
    return FileResponse(
        path,
        media_type=avatar_media_type(user),
        headers={"Cache-Control": "private, max-age=2592000"},
    )


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_account_password(
    payload: AccountPasswordChange,
    current_auth: Annotated[
        AuthenticatedSession, Depends(get_current_auth)
    ],
    session: SessionDep,
) -> Response:
    # 防止用已登录的浏览器反复试探当前密码。
    user_id = str(current_auth.user.id)
    enforce_rate_limit(
        session,
        action="password_change",
        identifier=user_id,
        limit=PASSWORD_CHANGE_LIMIT,
        window_seconds=PASSWORD_CHANGE_WINDOW_SECONDS,
    )
    try:
        change_password(
            session,
            current_auth.user,
            current_auth.auth_session,
            payload.current_password.get_secret_value(),
            payload.new_password.get_secret_value(),
        )
    except InvalidCurrentPassword as exc:
        raise api_error(
            400, "CURRENT_PASSWORD_INVALID", "当前密码不正确"
        ) from exc
    except PasswordUnchanged as exc:
        # 当前密码是对的，不算试探。
        release_rate_limit(session, action="password_change", identifier=user_id)
        session.commit()
        raise api_error(
            400, "PASSWORD_UNCHANGED", "新密码不能与当前密码相同"
        ) from exc
    release_rate_limit(session, action="password_change", identifier=user_id)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/guestbook", response_model=GuestbookListResponse)
def get_own_guestbook(
    current_user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
    page: PageParam = 1,
    page_size: PageSizeParam = 10,
) -> GuestbookListResponse:
    items, total = list_own_messages(
        session, current_user.id, page, page_size
    )
    return GuestbookListResponse(
        items=[to_message_summary(message) for message in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.put("/guestbook/{message_id}", response_model=GuestbookMessageSummary)
def update_own_guestbook(
    message_id: DbId,
    payload: GuestbookCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
    sender: Annotated[SmtpEmailSender, Depends(get_email_sender)],
    background: BackgroundTasks,
) -> GuestbookMessageSummary:
    message = get_own_message(
        session, current_user.id, message_id, for_update=True
    )
    if message is None:
        raise api_error(404, "GUESTBOOK_NOT_FOUND", "留言不存在")
    try:
        updated = update_own_message(session, message, payload.content)
    except GuestbookEmpty as exc:
        raise api_error(400, "GUESTBOOK_EMPTY", "留言内容不能为空") from exc
    summary = to_message_summary(updated)
    # 修改后要重新审核，也提醒一次。
    notify_new_message(background, session, settings, sender, updated)
    return summary


@router.delete(
    "/guestbook/{message_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_own_guestbook(
    message_id: DbId,
    current_user: Annotated[User, Depends(get_current_user)],
    session: SessionDep,
) -> Response:
    message = get_own_message(
        session, current_user.id, message_id, for_update=True
    )
    if message is None:
        raise api_error(404, "GUESTBOOK_NOT_FOUND", "留言不存在")
    delete_message(session, message)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
