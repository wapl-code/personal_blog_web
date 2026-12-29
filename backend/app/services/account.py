import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password, verify_password
from app.models import AuthSession, User
from app.services.images import ImageInvalid, ImageTooLarge, prepare_avatar

logger = logging.getLogger(__name__)

# 不使用 mimetypes：它的结果取决于 Python 版本和服务器上的系统文件。
_AVATAR_MEDIA_TYPES = {
    ".webp": "image/webp",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
}


class AccountNameEmpty(Exception):
    pass


class InvalidCurrentPassword(Exception):
    pass


class PasswordUnchanged(Exception):
    pass


class AvatarTooLarge(Exception):
    pass


class AvatarPixelsTooLarge(Exception):
    pass


class AvatarTypeInvalid(Exception):
    pass


class AvatarNotFound(Exception):
    pass


def update_display_name(
    session: Session, user: User, display_name: str
) -> User:
    display_name = display_name.strip()
    if not display_name:
        raise AccountNameEmpty()
    user.display_name = display_name
    session.commit()
    session.refresh(user)
    return user


def change_password(
    session: Session,
    user: User,
    current_session: AuthSession,
    current_password: str,
    new_password: str,
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise InvalidCurrentPassword()
    if verify_password(new_password, user.password_hash):
        raise PasswordUnchanged()
    user.password_hash = hash_password(new_password)
    session.execute(
        update(AuthSession)
        .where(
            AuthSession.user_id == user.id,
            AuthSession.id != current_session.id,
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(UTC))
    )
    session.commit()


def _avatar_root(settings: Settings) -> Path:
    root = Path(settings.upload_dir) / "avatars"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _avatar_path(settings: Settings, stored_name: str) -> Path:
    root = _avatar_root(settings).resolve()
    path = (root / stored_name).resolve()
    if root not in path.parents or not path.is_file():
        raise AvatarNotFound()
    return path


def avatar_file_path(settings: Settings, user: User) -> Path:
    if not user.avatar_stored_name:
        raise AvatarNotFound()
    return _avatar_path(settings, user.avatar_stored_name)


def avatar_media_type(user: User) -> str:
    extension = Path(user.avatar_stored_name or "").suffix.lower()
    return _AVATAR_MEDIA_TYPES.get(extension, "application/octet-stream")


def _delete_avatar_file(settings: Settings, stored_name: str | None) -> None:
    if not stored_name:
        return
    try:
        _avatar_path(settings, stored_name).unlink(missing_ok=True)
    except (AvatarNotFound, OSError):
        logger.warning("清理旧头像失败：%s", stored_name)


def save_avatar(
    session: Session,
    settings: Settings,
    user: User,
    data: bytes,
) -> User:
    if len(data) > settings.max_upload_bytes:
        raise AvatarTooLarge()
    # 图片处理较慢，放在访问数据库之前，避免一直占用连接。
    try:
        avatar = prepare_avatar(data)
    except ImageInvalid as exc:
        raise AvatarTypeInvalid() from exc
    except ImageTooLarge as exc:
        raise AvatarPixelsTooLarge() from exc

    # 锁定后再读旧文件名，避免两次同时上传时留下没人引用的文件。
    session.refresh(user, with_for_update=True)
    previous_name = user.avatar_stored_name
    stored_name = f"{user.id}-{uuid4().hex}{avatar.extension}"
    path = _avatar_root(settings) / stored_name
    try:
        path.write_bytes(avatar.data)
        user.avatar_stored_name = stored_name
        session.commit()
    except Exception:
        session.rollback()
        path.unlink(missing_ok=True)
        raise
    session.refresh(user)
    _delete_avatar_file(settings, previous_name)
    return user


def remove_avatar(session: Session, settings: Settings, user: User) -> User:
    session.refresh(user, with_for_update=True)
    previous_name = user.avatar_stored_name
    user.avatar_stored_name = None
    session.commit()
    session.refresh(user)
    _delete_avatar_file(settings, previous_name)
    return user
